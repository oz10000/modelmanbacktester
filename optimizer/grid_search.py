"""
Grid Search sobre los parámetros declarados en `param_spec` de cada señal.
"""

import itertools
import logging
from typing import Any, Dict, List, Type

import pandas as pd

from backtester.engine import BacktestEngine
from signals.base import BaseSignal

logger = logging.getLogger(__name__)


class GridSearchOptimizer:
    def __init__(
        self,
        signal_class: Type[BaseSignal],
        param_grid: Dict[str, List[Any]] | None = None,
        backtest_engine: BacktestEngine | None = None,
        metric: str = "profit_factor",
    ):
        self.signal_class = signal_class
        self.param_grid = param_grid or signal_class.param_spec
        self.engine = backtest_engine or BacktestEngine()
        self.metric = metric
        self.results: List[Dict[str, Any]] = []

    def optimize(self, df: pd.DataFrame, holding_bars: int = 10) -> Dict[str, Any]:
        keys = list(self.param_grid.keys())
        values = list(self.param_grid.values())
        combos = list(itertools.product(*values))

        logger.info(
            "Grid Search: %d combinaciones para %s",
            len(combos),
            self.signal_class.__name__,
        )

        best_score = -float("inf")
        best_params = None
        best_result = None

        for combo in combos:
            params = dict(zip(keys, combo))
            try:
                signal = self.signal_class(**params)
                sig_series = signal.generate_series(df)
                result = self.engine.run(df, sig_series, holding_bars)
                score = getattr(result, self.metric, 0.0)

                self.results.append(
                    {
                        "params": params,
                        "score": score,
                        "trades": result.total_trades,
                        "profit_factor": result.profit_factor,
                        "win_rate": result.win_rate,
                        "max_drawdown": result.max_drawdown,
                    }
                )

                if score > best_score:
                    best_score = score
                    best_params = params
                    best_result = result
            except Exception as exc:
                logger.warning("Combinación %s falló: %s", params, exc)

        return {
            "best_params": best_params,
            "best_score": best_score,
            "best_result": best_result,
            "all_results": sorted(
                self.results, key=lambda x: x["score"], reverse=True
            ),
        }
