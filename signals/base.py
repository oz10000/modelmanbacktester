"""
Contrato base para todos los motores de señales.
CRÍTICO: generate_series() debe devolver señales desplazadas una vela
para eliminar look-ahead bias.
"""
from enum import Enum
from typing import Any, Dict, Tuple

import pandas as pd


class SignalType(Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    NONE = "NONE"


class BaseSignal:
    param_spec: Dict[str, Any] = {}

    def generate(self, df: pd.DataFrame) -> Tuple[SignalType, float]:
        series = self.generate_series(df)
        if series.empty or series["signal"].iloc[-1] == "NONE":
            return SignalType.NONE, 0.0
        last = series.iloc[-1]
        signal = SignalType.LONG if last["signal"] == "LONG" else SignalType.SHORT
        return signal, float(last["confidence"])

    def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Devuelve DataFrame con columnas `signal` y `confidence`.
        Las señales están desplazadas una vela: la señal calculada en `t`
        se ejecuta en `t+1`.
        """
        raise NotImplementedError
