"""
Downloader histórico de OKX.
Descarga una ventana de `days_back` días, filtrando velas no confirmadas.
Escribe Parquet particionado por año/mes, con fallback a fastparquet en Android.
"""
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Dict, Any

import pandas as pd

from .client import OKXClient

logger = logging.getLogger(__name__)

_LIVE_CANDLE_LIMIT = 1440


class HistoricalDownloader:
    def __init__(self, data_root: Path, client: OKXClient | None = None):
        self.data_root = Path(data_root)
        self.client = client or OKXClient()

    def download(self, inst_id: str, bar: str, days_back: int) -> None:
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(days=days_back)
        start_ms = int(start_dt.timestamp() * 1000)
        end_ms = int(end_dt.timestamp() * 1000)

        logger.info("Descargando %s %s desde %s hasta %s",
                    inst_id, bar, start_dt.isoformat(), end_dt.isoformat())

        candles = self._fetch_all(inst_id, bar, start_ms, end_ms)

        if not candles:
            logger.warning("No se obtuvieron velas para %s %s", inst_id, bar)
            return

        df = self._to_dataframe(candles)
        df = df[(df["ts"] >= start_ms) & (df["ts"] <= end_ms)]
        df = df.sort_values("ts").drop_duplicates(subset=["ts"]).reset_index(drop=True)

        self._write_partitioned(inst_id, bar, df)

    def _fetch_all(self, inst_id: str, bar: str, start_ms: int, end_ms: int) -> List[Dict[str, Any]]:
        collected: List[Dict[str, Any]] = []
        cursor = end_ms

        # Fase 1: endpoint `candles` (hasta 1,440 velas recientes, 300/petición)
        live_rows = self._fetch_candles_phase(inst_id, bar, cursor)
        collected.extend(live_rows)
        if live_rows:
            cursor = min(c["ts"] for c in live_rows)

        # Fase 2: endpoint `history-candles` (100 velas/petición)
        while cursor > start_ms:
            batch = self.client.get_history_candles(inst_id, bar, after=cursor)
            if not batch:
                break

            rows = self._parse_batch(batch)
            rows = [r for r in rows if r["ts"] >= start_ms]
            if not rows:
                break

            collected.extend(rows)
            new_cursor = min(r["ts"] for r in rows)
            if new_cursor >= cursor:
                break
            cursor = new_cursor

            if len(batch) < 100:
                break

        return collected

    def _fetch_candles_phase(self, inst_id: str, bar: str, cursor: int) -> List[Dict[str, Any]]:
        collected: List[Dict[str, Any]] = []
        current_cursor = cursor
        total = 0

        while total < _LIVE_CANDLE_LIMIT:
            batch = self.client.get_candles(inst_id, bar, limit=300, after=current_cursor)
            if not batch:
                break

            rows = self._parse_batch(batch)
            collected.extend(rows)
            total += len(rows)

            new_cursor = min(r["ts"] for r in rows)
            if new_cursor >= current_cursor:
                break
            current_cursor = new_cursor

            if len(batch) < 300:
                break

        return collected

    @staticmethod
    def _parse_batch(batch: List[List[str]]) -> List[Dict[str, Any]]:
        rows = []
        for item in batch:
            # Filtrar velas no confirmadas (índice 8 = confirm)
            if len(item) > 8 and item[8] != "1":
                continue
            rows.append({
                "ts": int(item[0]),
                "open": float(item[1]),
                "high": float(item[2]),
                "low": float(item[3]),
                "close": float(item[4]),
                "volume": float(item[5]),
            })
        return rows

    def _to_dataframe(self, candles: List[Dict[str, Any]]) -> pd.DataFrame:
        df = pd.DataFrame(candles)
        df["ts"] = df["ts"].astype("int64")
        for col in ("open", "high", "low", "close", "volume"):
            df[col] = df[col].astype("float32")
        return df

    def _write_partitioned(self, inst_id: str, bar: str, df: pd.DataFrame) -> None:
        base = self.data_root / inst_id / bar
        if base.exists():
            for child in sorted(base.rglob("*"), reverse=True):
                if child.is_file():
                    child.unlink()
                elif child.is_dir():
                    try:
                        child.rmdir()
                    except OSError:
                        pass
            try:
                base.rmdir()
            except OSError:
                pass

        base.mkdir(parents=True, exist_ok=True)

        df = df.copy()
        dt = pd.to_datetime(df["ts"], unit="ms", utc=True)
        df["year"] = dt.dt.year
        df["month"] = dt.dt.month

        for (year, month), group in df.groupby(["year", "month"]):
            partition_dir = base / f"year={year}" / f"month={month:02d}"
            partition_dir.mkdir(parents=True, exist_ok=True)
            out = group.drop(columns=["year", "month"])

            engine = self._pick_engine()
            out.to_parquet(
                partition_dir / "data.parquet",
                index=False,
                engine=engine,
                compression="zstd" if engine == "pyarrow" else None,
            )

        logger.info("Guardadas %d velas en %s", len(df), base)

    @staticmethod
    def _pick_engine() -> str:
        try:
            import pyarrow  # noqa: F401
            return "pyarrow"
        except ImportError:
            return "fastparquet"
