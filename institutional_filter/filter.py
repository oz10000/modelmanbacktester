"""
Filtro institucional inicial: volumen relativo y volatilidad controlada.
"""

import numpy as np
import pandas as pd


class InstitutionalFilter:
    def __init__(
        self,
        volume_lookback: int = 20,
        volatility_lookback: int = 20,
        min_volume_percentile: float = 0.3,
        max_volatility_percentile: float = 0.8,
    ):
        self.volume_lookback = volume_lookback
        self.volatility_lookback = volatility_lookback
        self.min_volume_percentile = min_volume_percentile
        self.max_volatility_percentile = max_volatility_percentile

    def apply(self, df: pd.DataFrame) -> pd.Series:
        volume = df["volume"]
        volatility = (df["high"] - df["low"]) / df["close"]

        vol_ma = volume.rolling(self.volume_lookback).mean()
        vol_std = volume.rolling(self.volume_lookback).std()
        vol_z = (volume - vol_ma) / vol_std.replace(0, np.nan)

        vol_min = vol_z.quantile(self.min_volume_percentile)
        volume_ok = vol_z >= vol_min
        volatility_ok = volatility <= volatility.rolling(
            self.volatility_lookback
        ).quantile(self.max_volatility_percentile)

        return (volume_ok & volatility_ok).fillna(False)
