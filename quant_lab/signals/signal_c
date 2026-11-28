"""
Signal_C — Bandas de Bollinger con desplazamiento anti-look-ahead.
"""
import numpy as np
import pandas as pd

from .base import BaseSignal, SignalType


class Signal_C(BaseSignal):
    param_spec = {
        "period": [10, 20, 30],
        "std_mult": [1.5, 2.0, 2.5],
    }

    def __init__(self, period: int = 20, std_mult: float = 2.0):
        self.period = period
        self.std_mult = std_mult

    def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame(index=df.index)
        out["signal"] = "NONE"
        out["confidence"] = 0.0

        if len(df) < self.period + 1:
            return out

        ma = df["close"].rolling(self.period).mean()
        std = df["close"].rolling(self.period).std()
        upper = ma + self.std_mult * std
        lower = ma - self.std_mult * std

        long_mask = (df["close"] < lower) & (df["close"].shift(1) >= lower.shift(1))
        short_mask = (df["close"] > upper) & (df["close"].shift(1) <= upper.shift(1))

        width = (upper - lower).replace(0, np.nan)
        conf = pd.Series(0.0, index=df.index)
        conf[long_mask] = ((lower - df["close"]) / width)[long_mask].clip(0, 1)
        conf[short_mask] = ((df["close"] - upper) / width)[short_mask].clip(0, 1)

        raw_signal = pd.Series("NONE", index=df.index)
        raw_signal[long_mask] = "LONG"
        raw_signal[short_mask] = "SHORT"

        raw_conf = pd.Series(0.0, index=df.index)
        raw_conf[long_mask] = conf[long_mask]
        raw_conf[short_mask] = conf[short_mask]

        out["signal"] = raw_signal.shift(1).fillna("NONE")
        out["confidence"] = raw_conf.shift(1).fillna(0.0)

        return out
