"""
app.py — Capa de control Streamlit para modelmanbacktester.

Reglas de diseño:
- Este archivo NO contiene lógica de negocio.
- NO duplica funciones.
- NO modifica módulos existentes.
- Solo importa y orquesta los módulos del repositorio.
- Toda la lógica (descarga, señales, backtest, optimización, reporte)
  reside en los módulos existentes y se invoca sin modificaciones.

Para ejecutar:
    cd modelmanbacktester
    streamlit run app.py
"""

import sys
from pathlib import Path

# Defensa: asegurar que el directorio del repo esté en sys.path
# (permite `streamlit run app.py` desde cualquier CWD).
_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import yaml
from datetime import datetime

import streamlit as st

# --- Importaciones de los módulos EXISTENTES (sin copiar lógica) ---
from downloader.downloader import HistoricalDownloader
from storage.parquet_store import ParquetStore
from stats.metrics import StatisticalAnalyzer          # <-- CAMBIO: statistics -> stats
from backtester.engine import BacktestEngine
from signals.signal_a import Signal_A
from signals.signal_b import Signal_B
from signals.signal_c import Signal_C
from optimizer.grid_search import GridSearchOptimizer
from optimizer.walk_forward import WalkForwardOptimizer


# --- Constantes de la UI (no alteran la lógica del backtester) ---
SIGNAL_CLASSES = [Signal_A, Signal_B, Signal_C]
HOLDING_BARS = 10  # Coincide con el default del motor original


# ----------------------------------------------------------------------
# Utilidades de la capa de control (solo formateo / orquestación)
# ----------------------------------------------------------------------

def load_config(path: Path = Path("config/config.yaml")) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def fmt_pf(x: float) -> str:
    """Formatea Profit Factor manejando el infinito."""
    if x == float("inf"):
        return "∞"
    return f"{x:.4f}"


def init_state() -> None:
    defaults = {
        "backtest_results": None,
        "grid_results": None,
        "wf_results": None,
        "report_text": None,
        "report_asset": None,
        "report_tf": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


# ----------------------------------------------------------------------
# Orquestadores: invocan los módulos existentes SIN duplicar lógica
# ----------------------------------------------------------------------

def do_download(config: dict, asset: str, tf: str, days: int) -> None:
    """Invoca HistoricalDownloader (módulo existente)."""
    data_root = Path(config["paths"]["data_root"])
    HistoricalDownloader(data_root).download(asset, tf, days)


def do_backtest(config: dict, asset: str, tf: str) -> dict:
    """Invoca ParquetStore + Signal_X + BacktestEngine (módulos existentes)."""
    store = ParquetStore(Path(config["paths"]["data_root"]))
    df = store.read(asset, tf)
    if df.empty:
        raise ValueError(f"No hay datos para {asset} {tf}. Descarga velas primero.")
    engine = BacktestEngine(**config["backtest"])
    results = {}
    for cls in SIGNAL_CLASSES:
        sig_series = cls().generate_series(df)
        res = engine.run(df, sig_series, holding_bars=HOLDING_BARS)
        results[cls.__name__] = {
            "trades": res.total_trades,
            "profit_factor": res.profit_factor,
            "win_rate": res.win_rate,
            "max_drawdown": res.max_drawdown,
            "final_capital": res.final_capital,
        }
    return results


def do_grid(config: dict, asset: str, tf: str) -> dict:
    """Invoca GridSearchOptimizer (módulo existente)."""
    store = ParquetStore(Path(config["paths"]["data_root"]))
    df = store.read(asset, tf)
    if df.empty:
        raise ValueError(f"No hay datos para {asset} {tf}.")
    engine = BacktestEngine(**config["backtest"])
    results = {}
    for cls in SIGNAL_CLASSES:
        opt = GridSearchOptimizer(cls, backtest_engine=engine)
        res = opt.optimize(df, holding_bars=HOLDING_BARS)
        results[cls.__name__] = {
            "best_params": res["best_params"],
            "best_score": res["best_score"],
            "n_tested": len(res["all_results"]),
        }
    return results


def do_wf(config: dict, asset: str, tf: str) -> dict:
    """Invoca WalkForwardOptimizer (módulo existente)."""
    store = ParquetStore(Path(config["paths"]["data_root"]))
    df = store.read(asset, tf)
    if df.empty:
        raise ValueError(f"No hay datos para {asset} {tf}.")
    engine = BacktestEngine(**config["backtest"])
    results = {}
    for cls in SIGNAL_CLASSES:
        wf = WalkForwardOptimizer(cls, backtest_engine=engine)
        res = wf.run(df, holding_bars=HOLDING_BARS)
        results[cls.__name__] = {
            "avg_profit_factor": res["avg_profit_factor"],
            "avg_win_rate": res["avg_win_rate"],
            "avg_max_drawdown": res["avg_max_drawdown"],
            "total_trades": res["total_trades"],
            "n_windows": len(res["windows"]),
        }
    return results


def build_report(config: dict, asset: str, tf: str) -> str:
    """Construye un reporte de texto con StatisticalAnalyzer + resultados cacheados."""
    store = ParquetStore(Path(config["paths"]["data_root"]))
    df = store.read(asset, tf)

    lines = [
        f"REPORTE — {asset} {tf}",
        "=" * 60,
        f"Generado: {datetime.utcnow().isoformat()}Z",
        "",
    ]

    if df.empty:
        lines.append("(Sin datos disponibles para este activo/timeframe)")
    else:
        stats = StatisticalAnalyzer(df).full_report()
        lines += [
            "ESTADÍSTICAS:",
            f"  Volatilidad: {stats['volatility']:.6f}",
            f"  ATR: {stats['atr']:.6f}",
            f"  Tamaño medio de vela: {stats['avg_candle_size']:.6f}",
            f"  Mecha superior media: {stats['avg_upper_wick']:.6f}",
            f"  Mecha inferior media: {stats['avg_lower_wick']:.6f}",
            f"  Rango medio: {stats['avg_range']:.6f}",
            f"  MFE LONG: {stats['mfe_long']:.6f}",
            f"  MAE LONG: {stats['mae_long']:.6f}",
            f"  MFE SHORT: {stats['mfe_short']:.6f}",
            f"  MAE SHORT: {stats['mae_short']:.6f}",
            f"  Break Even LONG: {stats['optimal_be_long']:.6f}",
            f"  Break Even SHORT: {stats['optimal_be_short']:.6f}",
            f"  Falsas rupturas: {stats['false_breakouts']}",
            f"  Señales/día: {stats['signals_per_day']:.4f}",
            f"  Duración media de impulsos: {stats['avg_impulse_duration']:.4f}",
            f"  Horas más activas (UTC): {stats['active_hours']}",
        ]

    if st.session_state.backtest_results:
        lines += ["", f"BACKTEST (holding={HOLDING_BARS}):"]
        for name, m in st.session_state.backtest_results.items():
            lines += [
                f"  {name}:",
                f"    Trades: {m['trades']}",
                f"    Profit Factor: {fmt_pf(m['profit_factor'])}",
                f"    Win Rate: {m['win_rate']:.4f}",
                f"    Max Drawdown: {m['max_drawdown']:.4f}",
                f"    Capital final: {m['final_capital']:.2f}",
            ]

    if st.session_state.grid_results:
        lines += ["", "GRID SEARCH:"]
        for name, m in st.session_state.grid_results.items():
            lines += [
                f"  {name}:",
                f"    Mejores params: {m['best_params']}",
                f"    Mejor score: {m['best_score']:.4f}",
                f"    Combinaciones: {m['n_tested']}",
            ]

    if st.session_state.wf_results:
        lines += ["", "WALK FORWARD:"]
        for name, m in st.session_state.wf_results.items():
            lines += [
                f"  {name}:",
                f"    Avg PF: {fmt_pf(m['avg_profit_factor'])}",
                f"    Avg WR: {m['avg_win_rate']:.4f}",
                f"    Avg DD: {m['avg_max_drawdown']:.4f}",
                f"    Total trades: {m['total_trades']}",
                f"    Ventanas: {m['n_windows']}",
            ]

    return "\n".join(lines)


# ----------------------------------------------------------------------
# Interfaz
# ----------------------------------------------------------------------

def main() -> None:
    st.set_page_config(page_title="ModelmanBacktester", layout="wide")
    st.title("ModelmanBacktester — Panel de Control")
    st.caption(
        "Capa de control gráfico. Toda la lógica de descarga, señales, "
        "backtesting y optimización reside en los módulos existentes."
    )

    init_state()

    try:
        config = load_config()
    except FileNotFoundError:
        st.error("No se encontró config/config.yaml. Verifica la estructura del repositorio.")
        return

    # --- Selectores ---
    c1, c2, c3 = st.columns(3)
    with c1:
        asset = st.selectbox("Activo", config["assets"], key="sel_asset")
    with c2:
        tf = st.selectbox("Timeframe", config["timeframes"], key="sel_tf")
    with c3:
        days = st.selectbox("Días a descargar", [7, 30], key="sel_days")

    st.divider()

    # --- Botones ---
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        click_download = st.button("Descargar velas", use_container_width=True, type="primary")
    with b2:
        click_backtest = st.button("Ejecutar Backtest", use_container_width=True)
    with b3:
        click_grid = st.button("Grid Search", use_container_width=True)
    with b4:
        click_wf = st.button("Walk Forward", use_container_width=True)

    progress = st.empty()

    # --- Acción: Descargar ---
    if click_download:
        try:
            with st.status(f"Descargando {asset} {tf} ({days} días)...", expanded=True) as status:
                progress.progress(0.3, text="Consultando OKX API...")
                do_download(config, asset, tf, days)
                progress.progress(1.0, text="Descarga finalizada")
                status.update(label="Descarga completada", state="complete")
            st.success(f"Velas de {asset} {tf} descargadas.")
        except Exception as e:
            st.error(f"Error al descargar: {e}")
            st.exception(e)

    # --- Acción: Backtest ---
    if click_backtest:
        try:
            with st.spinner("Ejecutando backtest..."):
                results = do_backtest(config, asset, tf)
            st.session_state.backtest_results = results
            st.session_state.report_text = build_report(config, asset, tf)
            st.session_state.report_asset = asset
            st.session_state.report_tf = tf
        except Exception as e:
            st.error(f"Error en backtest: {e}")
            st.exception(e)

    # --- Acción: Grid Search ---
    if click_grid:
        try:
            with st.spinner("Ejecutando Grid Search..."):
                results = do_grid(config, asset, tf)
            st.session_state.grid_results = results
            st.session_state.report_text = build_report(config, asset, tf)
            st.session_state.report_asset = asset
            st.session_state.report_tf = tf
        except Exception as e:
            st.error(f"Error en Grid Search: {e}")
            st.exception(e)

    # --- Acción: Walk Forward ---
    if click_wf:
        try:
            with st.spinner("Ejecutando Walk Forward..."):
                results = do_wf(config, asset, tf)
            st.session_state.wf_results = results
            st.session_state.report_text = build_report(config, asset, tf)
            st.session_state.report_asset = asset
            st.session_state.report_tf = tf
        except Exception as e:
            st.error(f"Error en Walk Forward: {e}")
            st.exception(e)

    progress.empty()

    st.divider()

    # --- Área de resultados ---
    st.subheader("Resultados")

    if st.session_state.backtest_results:
        st.markdown("**Backtest**")
        cols = st.columns(3)
        for i, (name, m) in enumerate(st.session_state.backtest_results.items()):
            with cols[i]:
                st.markdown(f"### {name}")
                st.metric("Trades", m["trades"])
                st.metric("Profit Factor", fmt_pf(m["profit_factor"]))
                st.metric("Win Rate", f"{m['win_rate']:.2%}")
                st.metric("Max Drawdown", f"{m['max_drawdown']:.2%}")
                st.metric("Capital final", f"{m['final_capital']:.2f}")

    if st.session_state.grid_results:
        st.markdown("**Grid Search**")
        for name, m in st.session_state.grid_results.items():
            with st.expander(f"{name} — {m['n_tested']} combinaciones probadas"):
                st.write("Mejores parámetros:", m["best_params"])
                st.write(f"Mejor score: {m['best_score']:.4f}")

    if st.session_state.wf_results:
        st.markdown("**Walk Forward**")
        for name, m in st.session_state.wf_results.items():
            with st.expander(f"{name} — {m['n_windows']} ventanas"):
                st.write(f"Avg Profit Factor: {fmt_pf(m['avg_profit_factor'])}")
                st.write(f"Avg Win Rate: {m['avg_win_rate']:.2%}")
                st.write(f"Avg Max Drawdown: {m['avg_max_drawdown']:.2%}")
                st.write(f"Total trades: {m['total_trades']}")

    if not any([
        st.session_state.backtest_results,
        st.session_state.grid_results,
        st.session_state.wf_results,
    ]):
        st.info("Ejecuta un backtest, Grid Search o Walk Forward para ver resultados.")

    st.divider()

    # --- Reporte y descarga ---
    st.subheader("Reporte")
    if st.session_state.report_text:
        st.caption(
            f"Reporte generado para "
            f"{st.session_state.report_asset} {st.session_state.report_tf}"
        )
        fname = f"report_{st.session_state.report_asset}_{st.session_state.report_tf}.txt"
        st.download_button(
            label="Descargar reporte (.txt)",
            data=st.session_state.report_text,
            file_name=fname,
            mime="text/plain",
            use_container_width=True,
        )
        with st.expander("Vista previa del reporte"):
            st.code(st.session_state.report_text, language="text")
    else:
        st.caption("El reporte se genera automáticamente al ejecutar cualquier acción.")


if __name__ == "__main__":
    main()
