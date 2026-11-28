"""
Motor de backtesting con ejecución en `t+1`, spread y deslizamiento.
Elimina execution bias al no usar el cierre de la vela de señal como entrada.
"""
from dataclasses import dataclass, field
from typing import List

import pandas as pd


@dataclass
class Trade:
    entry_ts: int
    exit_ts: int
    direction: str
    entry_price: float
    exit_price: float
    pnl: float
    pnl_pct: float
    bars_held: int


@dataclass
class BacktestResult:
    trades: List[Trade] = field(default_factory=list)
    equity_curve: List[float] = field(default_factory=list)
    initial_capital: float = 10000.0
    final_capital: float = 10000.0

    @property
    def total_trades(self) -> int:
        return len(self.trades)

    @property
    def profit_factor(self) -> float:
        if not self.trades:
            return 0.0
        gp = sum(t.pnl for t in self.trades if t.pnl > 0)
        gl = abs(sum(t.pnl for t in self.trades if t.pnl < 0))
        if gl == 0:
            return float("inf") if gp > 0 else 0.0
        return gp / gl

    @property
    def win_rate(self) -> float:
        if not self.trades:
            return 0.0
        return sum(1 for t in self.trades if t.pnl > 0) / len(self.trades)

    @property
    def max_drawdown(self) -> float:
        if not self.equity_curve:
            return 0.0
        peak = self.equity_curve[0]
        max_dd = 0.0
        for v in self.equity_curve:
            if v > peak:
                peak = v
            dd = (peak - v) / peak if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd
        return max_dd


class BacktestEngine:
    def __init__(self, initial_capital: float = 10000.0,
                 fee_rate: float = 0.0005,
                 slippage_bps: float = 1.0,
                 spread_bps: float = 1.0,
                 max_leverage: float = 1.0):
        self.initial_capital = initial_capital
        self.fee_rate = fee_rate
        self.slippage_bps = slippage_bps
        self.spread_bps = spread_bps
        self.max_leverage = max_leverage

    def run(self, df: pd.DataFrame, signal_df: pd.DataFrame,
            holding_bars: int = 10) -> BacktestResult:
        if len(df) != len(signal_df):
            raise ValueError("df y signal_df deben tener la misma longitud")

        result = BacktestResult(initial_capital=self.initial_capital)
        capital = self.initial_capital
        equity = [capital]
        slip = self.slippage_bps / 10000.0
        spread = self.spread_bps / 10000.0

        i = 0
        n = len(df)

        while i < n - 1:
            sig = signal_df["signal"].iloc[i]
            if sig == "NONE":
                i += 1
                continue

            # Ejecutar en la apertura de t+1 (elimina look-ahead)
            entry_idx = i + 1
            if entry_idx >= n:
                break

            direction = "long" if sig == "LONG" else "short"
            open_price = float(df["open"].iloc[entry_idx])

            if direction == "long":
                entry_exec = open_price * (1 + spread / 2 + slip)
            else:
                entry_exec = open_price * (1 - spread / 2 - slip)

            exit_idx = min(entry_idx + holding_bars, n - 1)
            exit_open = float(df["open"].iloc[exit_idx]) if exit_idx < n else float(df["close"].iloc[-1])

            if direction == "long":
                exit_exec = exit_open * (1 - spread / 2 - slip)
                pnl_pct = (exit_exec - entry_exec) / entry_exec
            else:
                exit_exec = exit_open * (1 + spread / 2 + slip)
                pnl_pct = (entry_exec - exit_exec) / entry_exec

            fee_cost = (entry_exec + exit_exec) * self.fee_rate
            pnl_pct_net = pnl_pct - fee_cost / entry_exec

            pnl = capital * pnl_pct_net
            capital += pnl

            result.trades.append(Trade(
                entry_ts=int(df["ts"].iloc[entry_idx]),
                exit_ts=int(df["ts"].iloc[exit_idx]),
                direction=direction,
                entry_price=entry_exec,
                exit_price=exit_exec,
                pnl=pnl,
                pnl_pct=pnl_pct_net,
                bars_held=exit_idx - entry_idx,
            ))
            equity.append(capital)

            i = exit_idx + 1

        result.equity_curve = equity
        result.final_capital = capital
        return result
