"""
Punto de entrada del laboratorio cuantitativo.
"""

import logging
import sys
from pathlib import Path

import yaml

from downloader.downloader import HistoricalDownloader
from storage.parquet_store import ParquetStore
from stats.metrics import StatisticalAnalyzer          # <-- CAMBIO: statistics -> stats
from report.comparison import ComparisonReport

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("main")


def load_config(path: Path = Path("config/config.yaml")) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def run_download(config: dict) -> None:
    data_root = Path(config["paths"]["data_root"])
    downloader = HistoricalDownloader(data_root)
    for asset in config["assets"]:
        for tf in config["timeframes"]:
            try:
                downloader.download(asset, tf, config["days_back"])
            except Exception as exc:
                logger.error("Error descargando %s %s: %s", asset, tf, exc)


def run_analysis(config: dict) -> None:
    data_root = Path(config["paths"]["data_root"])
    store = ParquetStore(data_root)
    analyses = {}
    for asset in config["assets"]:
        analyses[asset] = {}
        for tf in config["timeframes"]:
            df = store.read(asset, tf)
            if df.empty:
                logger.warning("Sin datos para %s %s", asset, tf)
                continue
            analyzer = StatisticalAnalyzer(df)
            report = analyzer.full_report()
            analyses[asset][tf] = report
            logger.info(
                "Stats %s %s: vol=%.4f, ATR=%.4f, señales/día=%.2f",
                asset, tf, report["volatility"], report["atr"],
                report["signals_per_day"],
            )

    comparison = ComparisonReport(analyses)
    output = comparison.generate()
    report_path = data_root / "comparison_report.txt"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(output, encoding="utf-8")
    logger.info("Informe guardado en %s", report_path)
    print("\n" + output)


def main() -> None:
    config = load_config()
    logger.info("Iniciando laboratorio. Período: %d días.", config["days_back"])
    run_download(config)
    run_analysis(config)
    logger.info("Fase 1 completada.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Interrumpido por el usuario.")
        sys.exit(0)
    except Exception as exc:
        logger.exception("Error fatal: %s", exc)
        sys.exit(1)
