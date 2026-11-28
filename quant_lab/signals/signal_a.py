"""
Signal_A — Cruce de SMA.
Señal generada al cierre de `t`, desplazada a `t+1` para eliminar
look-ahead bias.
"""
import numpy as np
import pandas as pd

from .base import BaseSignal, SignalType


class Signal_A(BaseSignal):
    param_spec = {
        "fast_period": [5, 10, 15, 20],
        "slow_period": [30, 50, 80, 100],
    }

    def __init__(self, fast_period: int = 10, slow_period: int = 50):
        if fast_period >= slow_period:
            raise ValueError("fast_period debe ser menor que slow_period")
        self.fast_period = fast_period
        self.slow_period = slow_period

    def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        out["signal"] = "NONE"
        out["confidence"] = 0.0

        if len(df) < self.slow_period + 2:
            return out

        fast = df["close"].rolling(self.fast_period).mean()
        slow = df["close"].rolling(self.slow_period).mean()

        prev_diff = (fast - slow).shift(1)
        diff = fast - slow

        long_mask = (prev_diff <= 0) & (diff > 0)
        short_mask = (prev_diff >= 0) & (diff < 0)

        slope = fast.diff().abs()
        max_slope = slope.rolling(self.slow_period).max().replace(0, np.nan)
        confidence = (slope / max_slope).fillna(0).clip(0, 1)

        # Señales sin desplazar
        raw_signal = pd.Series("NONE", index=df.index)
        raw_signal[long_mask] = "LONG"
        raw_signal[short_mask] = "SHORT"

        raw_conf = pd.Series(0.0, index=df.index)
        raw_conf[long_mask] = confidence[long_mask]
        raw_conf[short_mask] = confidence[short_mask]

        # Desplazar una vela: señal de `t` se ejecuta en `t+1`
        out["signal"] = raw_signal.shift(1).fillna("NONE")
        out["confidence"] = raw_conf.shift(1).fillna(0.0)

        return out
