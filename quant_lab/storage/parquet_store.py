"""
Capa de acceso a datos locales.
Usa DuckDB si está disponible; en Android/Pydroid usa pandas.read_parquet
con particionamiento manual.
"""
from pathlib import Path
from typing import Optional

import pandas as pd

try:
    import duckdb
    _HAS_DUCKDB = True
except ImportError:
    _HAS_DUCKDB = False


class ParquetStore:
    def __init__(self, data_root: Path):
        self.data_root = Path(data_root)
        self._con = duckdb.connect(database=":memory:") if _HAS_DUCKDB else None
        if self._con:
            self._con.execute("SET threads TO 4")

    def read(self, inst_id: str, bar: str,
             start_ms: Optional[int] = None,
             end_ms: Optional[int] = None) -> pd.DataFrame:
        base = self.data_root / inst_id / bar
        if not base.exists():
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

        if _HAS_DUCKDB:
            return self._read_duckdb(base, start_ms, end_ms)
        return self._read_pandas(base, start_ms, end_ms)

    def _read_duckdb(self, base: Path, start_ms: Optional[int],
                     end_ms: Optional[int]) -> pd.DataFrame:
        glob = str(base / "**" / "*.parquet")
        sql = (f"SELECT ts, open, high, low, close, volume "
               f"FROM read_parquet('{glob}', hive_partitioning=1)")
        conditions, params = [], []
        if start_ms is not None:
            conditions.append("ts >= ?")
            params.append(start_ms)
        if end_ms is not None:
            conditions.append("ts <= ?")
            params.append(end_ms)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY ts"

        try:
            df = self._con.execute(sql, params).df()
        except Exception:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

        return self._normalize(df)

    def _read_pandas(self, base: Path, start_ms: Optional[int],
                     end_ms: Optional[int]) -> pd.DataFrame:
        files = sorted(base.rglob("*.parquet"))
        if not files:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

        frames = []
        for f in files:
            try:
                frames.append(pd.read_parquet(f))
            except Exception:
                continue
        if not frames:
            return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

        df = pd.concat(frames, ignore_index=True)
        if start_ms is not None:
            df = df[df["ts"] >= start_ms]
        if end_ms is not None:
            df = df[df["ts"] <= end_ms]
        return self._normalize(df.sort_values("ts").reset_index(drop=True))

    @staticmethod
    def _normalize(df: pd.DataFrame) -> pd.DataFrame:
        for col in ("open", "high", "low", "close", "volume"):
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").astype("float32")
        if "ts" in df.columns:
            df["ts"] = df["ts"].astype("int64")
        return df.reset_index(drop=True)
