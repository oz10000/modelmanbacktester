"""
Módulo de análisis estadístico para evaluar activos destinados a scalping.
Calcula métricas objetivas sobre un DataFrame OHLCV.
"""

from typing import Any, Dict

import numpy as np
import pandas as pd


class StatisticalAnalyzer:
    def __init__(self, df: pd.DataFrame):
        """
        `df` debe contener las columnas: ts, open, high, low, close, volume.
        """
        self.df = df.copy()
        self._validate()

    def _validate(self) -> None:
        required = {"ts", "open", "high", "low", "close", "volume"}
        missing = required - set(self.df.columns)
        if missing:
            raise ValueError(f"Faltan columnas: {missing}")

    # ------------------------------------------------------------------
    # Volatilidad y estructura de velas
    # ------------------------------------------------------------------

    def volatility(self) -> float:
        if len(self.df) < 2:
            return 0.0
        log_ret = np.log(self.df["close"] / self.df["close"].shift(1)).dropna()
        return float(log_ret.std() * np.sqrt(len(log_ret)))

    def atr(self, period: int = 14) -> float:
        if len(self.df) < period + 1:
            return 0.0
        h, l, c = self.df["high"], self.df["low"], self.df["close"]
        pc = c.shift(1)
        tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
        return float(tr.rolling(period).mean().iloc[-1])

    def avg_candle_size(self) -> float:
        return float((self.df["high"] - self.df["low"]).mean())

    def avg_upper_wick(self) -> float:
        upper = self.df["high"] - self.df[["open", "close"]].max(axis=1)
        return float(upper.mean())

    def avg_lower_wick(self) -> float:
        lower = self.df[["open", "close"]].min(axis=1) - self.df["low"]
        return float(lower.mean())

    def avg_range(self) -> float:
        ranges = (self.df["high"] - self.df["low"]) / self.df["close"]
        return float(ranges.mean())

    # ------------------------------------------------------------------
    # MFE / MAE / Break Even
    # ------------------------------------------------------------------

    def mfe_mae(self, holding_bars: int = 10, direction: str = "long") -> Dict[str, float]:
        if len(self.df) <= holding_bars:
            return {"mfe": 0.0, "mae": 0.0}
        entries = self.df["close"].iloc[:-holding_bars].to_numpy(dtype=np.float64)
        highs = self.df["high"].iloc[holding_bars:].to_numpy(dtype=np.float64)
        lows = self.df["low"].iloc[holding_bars:].to_numpy(dtype=np.float64)
        if direction == "long":
            mfe = (highs - entries) / entries
            mae = (lows - entries) / entries
        else:
            mfe = (entries - lows) / entries
            mae = (entries - highs) / entries
        return {"mfe": float(np.mean(mfe)), "mae": float(np.mean(mae))}

    def optimal_break_even(self, holding_bars: int = 10, direction: str = "long") -> float:
        ex = self.mfe_mae(holding_bars, direction)
        mae = abs(ex["mae"])
        return ex["mfe"] / mae if mae != 0 else 0.0

    # ------------------------------------------------------------------
    # Falsas rupturas, señales, impulsos, horarios
    # ------------------------------------------------------------------

    def false_breakouts(self, lookback: int = 20) -> int:
        if len(self.df) <= lookback:
            return 0
        highs = self.df["high"].rolling(lookback).max().shift(1)
        lows = self.df["low"].rolling(lookback).min().shift(1)
        fu = (self.df["high"] > highs) & (self.df["close"] < highs)
        fd = (self.df["low"] < lows) & (self.df["close"] > lows)
        return int((fu | fd).sum())

    def signals_per_day(self, avg_holding_bars: int = 10) -> float:
        if len(self.df) < 2:
            return 0.0
        body = (self.df["close"] - self.df["open"]).abs()
        rng = (self.df["high"] - self.df["low"]).replace(0, np.nan)
        strong = body / rng > 0.5
        idxs = np.where(strong.fillna(False).to_numpy())[0]
        if len(idxs) == 0:
            return 0.0
        selected = [idxs[0]]
        for idx in idxs[1:]:
            if idx - selected[-1] >= avg_holding_bars:
                selected.append(idx)
        ts = pd.to_datetime(self.df["ts"], unit="ms", utc=True)
        span = (ts.max() - ts.min()).total_seconds() / 86400
        return len(selected) / max(span, 1.0)

    def avg_impulse_duration(self, threshold_atr: float = 1.0) -> float:
        if len(self.df) < 2:
            return 0.0
        atr_val = self.atr()
        if atr_val == 0:
            return 0.0
        body = (self.df["close"] - self.df["open"]).abs()
        directional = body > (threshold_atr * atr_val)
        signs = np.sign(self.df["close"] - self.df["open"])
        durations, cur_len, cur_sign = [], 0, 0
        for i in range(len(self.df)):
            if directional.iloc[i] and signs.iloc[i] != 0:
                if signs.iloc[i] == cur_sign:
                    cur_len += 1
                else:
                    if cur_len > 0:
                        durations.append(cur_len)
                    cur_sign = signs.iloc[i]
                    cur_len = 1
            else:
                if cur_len > 0:
                    durations.append(cur_len)
                cur_len, cur_sign = 0, 0
        if cur_len > 0:
            durations.append(cur_len)
        return float(np.mean(durations)) if durations else 0.0

    def active_hours(self, top_n: int = 5) -> list:
        if len(self.df) == 0:
            return []
        ts = pd.to_datetime(self.df["ts"], unit="ms", utc=True)
        ranges = (self.df["high"] - self.df["low"]) / self.df["close"]
        hourly = ranges.groupby(ts.dt.hour).mean()
        return hourly.nlargest(top_n).index.tolist()

    # ------------------------------------------------------------------
    # Métricas de rendimiento
    # ------------------------------------------------------------------

    @staticmethod
    def profit_factor(pnls: list) -> float:
        if not pnls:
            return 0.0
        gp = sum(p for p in pnls if p > 0)
        gl = abs(sum(p for p in pnls if p < 0))
        return gp / gl if gl != 0 else (float("inf") if gp > 0 else 0.0)

    @staticmethod
    def win_rate(pnls: list) -> float:
        return sum(1 for p in pnls if p > 0) / len(pnls) if pnls else 0.0

    @staticmethod
    def max_drawdown(equity: list) -> float:
        if not equity:
            return 0.0
        peak = equity[0]
        max_dd = 0.0
        for v in equity:
            if v > peak:
                peak = v
            dd = (peak - v) / peak if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd
        return max_dd

    # ------------------------------------------------------------------
    # Reporte completo
    # ------------------------------------------------------------------

    def full_report(self) -> Dict[str, Any]:
        long_ex = self.mfe_mae(direction="long")
        short_ex = self.mfe_mae(direction="short")
        return {
            "volatility": self.volatility(),
            "atr": self.atr(),
            "avg_candle_size": self.avg_candle_size(),
            "avg_upper_wick": self.avg_upper_wick(),
            "avg_lower_wick": self.avg_lower_wick(),
            "avg_range": self.avg_range(),
            "mfe_long": long_ex["mfe"],
            "mae_long": long_ex["mae"],
            "mfe_short": short_ex["mfe"],
            "mae_short": short_ex["mae"],
            "optimal_be_long": self.optimal_break_even(direction="long"),
            "optimal_be_short": self.optimal_break_even(direction="short"),
            "false_breakouts": self.false_breakouts(),
            "signals_per_day": self.signals_per_day(),
            "avg_impulse_duration": self.avg_impulse_duration(),
            "active_hours": self.active_hours(),
        }
