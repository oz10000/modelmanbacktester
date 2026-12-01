"""
Walk-Forward Optimization: ventanas deslizantes de entrenamiento y prueba.
"""

import logging
from typing import Any, Dict, Type

import pandas as pd

from backtester.engine import BacktestEngine
from signals.base import BaseSignal
from .grid_search import GridSearchOptimizer

logger = logging.getLogger(__name__)


class WalkForwardOptimizer:
    def __init__(
        self,
        signal_class: Type[BaseSignal],
        param_grid: Dict[str, list] | None = None,
        backtest_engine: BacktestEngine | None = None,
        train_bars: int = 500,
        test_bars: int = 200,
        step_bars: int = 200,
        metric: str = "profit_factor",
    ):
        self.signal_class = signal_class
        self.param_grid = param_grid
        self.engine = backtest_engine or BacktestEngine()
        self.train_bars = train_bars
        self.test_bars = test_bars
        self.step_bars = step_bars
        self.metric = metric

    def run(self, df: pd.DataFrame, holding_bars: int = 10) -> Dict[str, Any]:
        n = len(df)
        windows = []
        start = 0

        while start + self.train_bars + self.test_bars <= n:
            train_end = start + self.train_bars
            test_end = train_end + self.test_bars

            train_df = df.iloc[start:train_end].reset_index(drop=True)
            test_df = df.iloc[train_end:test_end].reset_index(drop=True)

            opt = GridSearchOptimizer(
                signal_class=self.signal_class,
                param_grid=self.param_grid,
                backtest_engine=self.engine,
                metric=self.metric,
            )
            opt_res = opt.optimize(train_df, holding_bars)
            best_params = opt_res["best_params"]

            if best_params is None:
                start += self.step_bars
                continue

            signal = self.signal_class(**best_params)
            sig_series = signal.generate_series(test_df)
            test_res = self.engine.run(test_df, sig_series, holding_bars)

            windows.append(
                {
                    "train_start": int(train_df["ts"].iloc[0]),
                    "train_end": int(train_df["ts"].iloc[-1]),
                    "test_start": int(test_df["ts"].iloc[0]),
                    "test_end": int(test_df["ts"].iloc[-1]),
                    "best_params": best_params,
                    "test_profit_factor": test_res.profit_factor,
                    "test_win_rate": test_res.win_rate,
                    "test_max_drawdown": test_res.max_drawdown,
                    "test_trades": test_res.total_trades,
                }
            )
            start += self.step_bars

        if not windows:
            return {
                "windows": [],
                "avg_profit_factor": 0.0,
                "avg_win_rate": 0.0,
                "avg_max_drawdown": 0.0,
                "total_trades": 0,
            }

        return {
            "windows": windows,
            "avg_profit_factor": sum(w["test_profit_factor"] for w in windows) / len(windows),
            "avg_win_rate": sum(w["test_win_rate"] for w in windows) / len(windows),
            "avg_max_drawdown": sum(w["test_max_drawdown"] for w in windows) / len(windows),
            "total_trades": sum(w["test_trades"] for w in windows),
        }
