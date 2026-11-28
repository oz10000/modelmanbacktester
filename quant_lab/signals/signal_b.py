"""
Signal_B — RSI con desplazamiento anti-look-ahead.
"""
import numpy as np
import pandas as pd

from .base import BaseSignal, SignalType


class Signal_B(BaseSignal):
    param_spec = {
        "rsi_period": [7, 14, 21],
        "oversold": [20, 25, 30],
        "overbought": [70, 75, 80],
    }

    def __init__(self, rsi_period: int = 14, oversold: float = 30,
                 overbought: float = 70):
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought

    @staticmethod
    def _rsi(series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = delta.clip(lower=0).rolling(period).mean()
        loss = (-delta.clip(upper=0)).rolling(period).mean()
        rs = gain / loss.replace(0, np.nan)
        return 100 - (100 / (1 + rs))

    def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        out["signal"] = "NONE"
        out["confidence"] = 0.0

        if len(df) < self.rsi_period + 2:
            return out

        rsi = self._rsi(df["close"], self.rsi_period)

        long_mask = (rsi.shift(1) <= self.oversold) & (rsi > self.oversold)
        short_mask = (rsi.shift(1) >= self.overbought) & (rsi < self.overbought)

        distance = np.where(
            long_mask, (rsi - self.oversold) / self.oversold,
            np.where(short_mask, (self.overbought - rsi) / (100 - self.overbought), 0),
        )
        conf = pd.Series(distance, index=df.index).fillna(0).clip(0, 1)

        raw_signal = pd.Series("NONE", index=df.index)
        raw_signal[long_mask] = "LONG"
        raw_signal[short_mask] = "SHORT"

        raw_conf = pd.Series(0.0, index=df.index)
        raw_conf[long_mask] = conf[long_mask]
        raw_conf[short_mask] = conf[short_mask]

        out["signal"] = raw_signal.shift(1).fillna("NONE")
        out["confidence"] = raw_conf.shift(1).fillna(0.0)

        return out
