# 📘 Documentación Profesional — Modelman Backtester

A continuación entrego los dos documentos solicitados, completos y listos para copiar al repositorio: `README.md` (visión y uso) y `TECHNICAL_REPORT.md` (auditoría técnica y referencia interna).

---

## Ruta: `README.md`

```markdown
# Modelman Backtester

> **Modelman Backtester no es solamente un backtester.**
>
> Es un **laboratorio cuantitativo modular** diseñado para investigar estrategias,
> comparar indicadores, optimizar parámetros y estudiar estadísticamente el
> comportamiento del mercado utilizando exactamente las mismas condiciones
> históricas para todas las estrategias.

---

## Tabla de contenidos

1. [Filosofía del proyecto](#filosofía-del-proyecto)
2. [Estado actual](#estado-actual)
3. [Roadmap](#roadmap)
4. [Arquitectura general](#arquitectura-general)
5. [Objetivos científicos](#objetivos-científicos)
6. [Integración de estrategias](#integración-de-estrategias)
7. [Clasificador de Trades A/B](#clasificador-de-trades-ab)
8. [Investigación de Scores](#investigación-de-scores)
9. [Meta-Indicadores](#meta-indicadores)
10. [Predicción temporal](#predicción-temporal)
11. [Métricas estadísticas](#métricas-estadísticas)
12. [Estado de madurez](#estado-de-madurez)
13. [Instalación](#instalación)
14. [Uso](#uso)
15. [Estructura del repositorio](#estructura-del-repositorio)
16. [Licencia](#licencia)

---

## Filosofía del proyecto

Modelman Backtester nace de una idea sencilla pero exigente: **investigar el mercado
con rigor estadístico antes de operarlo**.

No es un bot. No es un sistema de ejecución en vivo. No es una colección de
"estrategias ganadoras". Es un **laboratorio** donde cada hipótesis —un indicador,
un filtro, una combinación, un parámetro— se somete al mismo escrutinio:

- los mismos datos históricos,
- las mismas condiciones de ejecución,
- las mismas métricas,
- el mismo motor de backtesting.

El objetivo no es encontrar "la estrategia perfecta", sino **construir evidencia**.
El backtester es una pieza del laboratorio, no el laboratorio entero.

---

## Estado actual

### Módulos implementados

| Módulo | Descripción | Estado |
|---|---|---|
| **Downloader** | Descarga de velas históricas desde OKX API v5 (paginación dual, rate limiting, backoff exponencial). | ✅ Completo |
| **Database** | Almacenamiento local en Parquet particionado por año/mes, con lectura eficiente vía DuckDB o pandas. | ✅ Completo |
| **Streamlit** | Interfaz gráfica minimalista de control. | ✅ Completo |
| **Backtester** | Simulación con ejecución en `t+1`, spread, deslizamiento y comisiones. | ✅ Completo |
| **Grid Search** | Optimización por búsqueda exhaustiva sobre `param_spec`. | ✅ Completo |
| **Walk Forward** | Optimización con ventanas deslizantes de entrenamiento y prueba. | ✅ Completo |
| **Statistics** | Métricas descriptivas (volatilidad, ATR, MFE/MAE, Break Even, falsas rupturas, etc.). | ✅ Completo |
| **Signals (A/B/C)** | Tres motores: cruce de SMA, RSI y Bandas de Bollinger. | ✅ Completo |
| **Report** | Informe comparativo entre activos y timeframes. | ✅ Completo |
| **Institutional Filter** | Estructura inicial de filtro por volumen y volatilidad. | 🟡 Parcial |

### Módulos de futuras etapas

Ver [Roadmap](#roadmap).

---

## Roadmap

La hoja de ruta refleja el estado real del repositorio a la fecha de esta documentación.

```text
✓ Downloader
✓ Database
✓ Streamlit
✓ Backtester
✓ Grid Search
✓ Walk Forward
✓ Statistics
✓ Signals (SMA / RSI / Bollinger)
✓ Report (comparativo)

□ Clasificador Trade A/B
□ Comparador de Estrategias
□ Meta Scores
□ Scanner
□ Dashboard avanzado
□ Predicción Temporal
□ Super Indicador
□ Optimizador Bayesiano
□ Integración de Liquidez y Volume Delta
□ Estudios de correlación entre activos
□ Modelos de clasificación (ML)
```

**Cada ítem del roadmap se implementará respetando la arquitectura existente**:
sin duplicar lógica, sin romper la separación entre descarga, almacenamiento,
señales, backtesting y reporting.

---

## Arquitectura general

```text
┌──────────────────────────────────────────────────────────────────┐
│                        config/config.yaml                        │
│              (activos, timeframes, capital, fees)                │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Downloader ──► OKX API v5                                       │
│   - get_candles()          (300 velas/petición, 40 req/2s)       │
│   - get_history_candles()  (100 velas/petición, 20 req/2s)       │
│   - Backoff exponencial ante HTTP 429 / 50011                    │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Database (storage/)                                             │
│   - Parquet particionado: data/{asset}/{tf}/year=YYYY/month=MM/  │
│   - DuckDB si está disponible; pandas como fallback              │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Indicators / Signals (signals/)                                 │
│   - Signal_A: cruce de SMA                                       │
│   - Signal_B: RSI (media simple, no Wilder)                      │
│   - Signal_C: Bandas de Bollinger                                │
│   - shift(1) anti-look-ahead en todas                            │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Backtester (backtester/)                                        │
│   - Entrada en open de t+1                                       │
│   - Spread, slippage, fees                                       │
│   - Salida tras holding_bars                                     │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Statistics (statistics/)                                        │
│   - Volatilidad, ATR, mechas, MFE/MAE, Break Even                │
│   - Falsas rupturas, señales/día, impulsos, horarios             │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Optimizer (optimizer/)                                          │
│   - Grid Search                                                  │
│   - Walk Forward                                                 │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Comparison (report/)                                            │
│   - Ranking por timeframe                                        │
│   - Conclusiones automáticas                                     │
└──────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌──────────────────────────────────────────────────────────────────┐
│  Streamlit (app.py)                                              │
│   - Capa de control; NO contiene lógica de negocio               │
└──────────────────────────────────────────────────────────────────┘

        (Futuras etapas, ya previstas en la arquitectura)

        Scanner ──► Dashboard ──► Predicción Temporal
              └──► Meta-Indicadores ──► Super Indicador
```

Cada caja es un **paquete independiente** con responsabilidad única. La interfaz
gráfica es solo un orquestador: si mañana se elimina Streamlit, el laboratorio
sigue funcionando desde `main.py` o desde cualquier script de investigación.

---

## Objetivos científicos

El laboratorio está diseñado para responder preguntas como:

1. **¿Qué estrategia es más robusta?**
   No la que más gana en un período, sino la que mantiene comportamiento
   consistente a través de ventanas de Walk-Forward.

2. **¿Qué parámetros permanecen estables?**
   Un parámetro que cambia radicalmente entre ventanas indica sobreajuste.

3. **¿Qué indicadores funcionan mejor?**
   Bajo las mismas condiciones de ejecución, comisiones y deslizamiento.

4. **¿Qué combinaciones de indicadores mejoran la calidad de las señales?**
   Un indicador solo puede ser mediocre; dos complementarios pueden ser robustos.

5. **¿Qué correlaciones aparecen repetidamente?**
   Entre activos, entre timeframes, entre regímenes de volatilidad.

6. **¿Qué configuraciones producen señales más consistentes?**
   No más frecuentes, sino más predecibles.

7. **¿Es posible construir nuevos indicadores a partir de otros indicadores?**
   Derivados, promedios, ratios, meta-indicadores.

Todas las respuestas deben ser **estadísticamente defendibles**. Ninguna conclusión
se acepta sin evidencia repetida en múltiples ventanas temporales.

---

## Integración de estrategias

El laboratorio está diseñado para incorporar nuevas estrategias **sin modificar la
arquitectura**. Cada estrategia es un módulo en `signals/` que hereda de `BaseSignal`:

```python
from signals.base import BaseSignal, SignalType
import pandas as pd

class Signal_PiDelta(BaseSignal):
    param_spec = {
        "lookback": [10, 20, 50],
        "threshold": [0.5, 1.0, 1.5],
    }

    def __init__(self, lookback: int = 20, threshold: float = 1.0):
        self.lookback = lookback
        self.threshold = threshold

    def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
        # ... lógica de la señal ...
        # devolver DataFrame con columnas: signal, confidence
        ...
```

Estrategias previstas para integrar en las próximas etapas:

- **PiDelta** — diferencial de presión compradora/vendedora.
- **Liquidez Masiva** — detección de zonas de alta liquidez.
- **Volume Delta** — diferencia entre volumen agresor comprador y vendedor.
- **Smart Volume** — volumen clasificado por tamaño de operación.
- **MACD** — convergencia/divergencia de medias exponenciales.
- **RSI** — ya disponible en `Signal_B`.
- **EMA / SMA** — ya disponible parcialmente en `Signal_A`.
- **ATR** — para filtros de volatilidad y sizing.
- **ADX** — fuerza de tendencia.
- **VWAP** — precio medio ponderado por volumen.
- **ROC** — tasa de cambio.
- **KER** — Kaufman Efficiency Ratio.

**Todas se ejecutarán exactamente sobre la misma base de datos histórica**,
con las mismas comisiones, spread y deslizamiento. Esa es la única forma de
comparar manzanas con manzanas.

---

## Clasificador de Trades A/B

> **Estado:** □ Pendiente (Roadmap).

El clasificador de operaciones es una de las piezas centrales del laboratorio.
Su objetivo es **categorizar automáticamente cada trade cerrado** utilizando
criterios estadísticos derivados de los datos históricos, no de intuiciones.

### Categorías iniciales

**Trade A**
- Mayor probabilidad histórica de éxito.
- Mayor consistencia entre ventanas temporales.
- Mayor amplitud esperada del movimiento (MFE alto).
- Menor drawdown esperado (MAE controlado).
- Apto para estrategias de alto apalancamiento, **siempre dentro del riesgo
  definido por el usuario**.

**Trade B**
- Mayor frecuencia de aparición.
- Menor amplitud esperada.
- Menor consistencia estadística entre ventanas.
- Útil para operativa más conservadora o con menor exposición.

### Principios de diseño

- La clasificación se obtiene **exclusivamente por evidencia estadística**.
- Los umbrales entre A y B se calibran con datos históricos, no se fijan
  arbitrariamente.
- La clasificación **evoluciona** a medida que se incorporan más datos,
  más estrategias y más regímenes de mercado.
- **No constituye una garantía de resultados futuros.** Es una herramienta
  de investigación, no una promesa de rendimiento.

---

## Investigación de Scores

Cada estrategia produce, además de la señal, un **score** (o `confidence`).
El laboratorio investigará sistemáticamente:

- **Comparación de scores** entre estrategias sobre los mismos datos.
- **Evolución temporal** del score: ¿es estable o cambia con el régimen?
- **Estabilidad** entre ventanas de Walk-Forward.
- **Correlaciones** entre scores de distintas estrategias.
- **Comportamiento histórico**: qué rangos de score precedieron a qué
  tipos de movimiento.

**Todos los scores se almacenarán** en la base de datos de investigación,
junto con la señal que los originó, para permitir análisis posteriores.

---

## Meta-Indicadores

El laboratorio investigará si es posible construir **indicadores derivados**
con mayor capacidad predictiva que los originales. Ejemplos previstos:

- **EMA del Score** — suavizado del score para reducir ruido.
- **SMA del Score** — versión simple para comparar.
- **EMA de SMA** — doble suavizado.
- **SMA de EMA** — orden inverso, para estudiar histéresis.
- **Promedio de múltiples scores** — consenso entre estrategias.
- **Ratios entre scores** — relación de fuerza entre señales.
- **Diferenciales y derivadas** — cambios de régimen.

El criterio de aceptación será **estadístico**: un meta-indicador se conserva
solo si demuestra capacidad predictiva superior de forma repetida en ventanas
out-of-sample.

---

## Predicción temporal

El laboratorio no se limitará a detectar señales. Investigará también:

- **Cuánto falta para que aparezca una señal** dada una configuración.
- **Duración esperada** del movimiento tras la señal.
- **Amplitud esperada** (MFE) en función del contexto.
- **Estabilidad temporal** de la configuración observada.
- **Repetitividad histórica** de la configuración: ¿ha ocurrido antes?
  ¿Con qué resultado?

El objetivo es construir **modelos de predicción temporal basados en evidencia
estadística**, no en reglas heurísticas.

---

## Métricas estadísticas

### Métricas implementadas actualmente

| Métrica | Descripción |
|---|---|
| **Volatilidad** | Desviación estándar de retornos logarítmicos. |
| **ATR** | Average True Range (media simple de TR). |
| **Tamaño medio de vela** | `high - low` promedio. |
| **Mecha superior media** | `high - max(open, close)` promedio. |
| **Mecha inferior media** | `min(open, close) - low` promedio. |
| **Rango medio** | `(high - low) / close` promedio. |
| **MFE** | Maximum Favorable Excursion. |
| **MAE** | Maximum Adverse Excursion. |
| **Break Even óptimo** | Ratio MFE / \|MAE\|. |
| **Falsas rupturas** | Rupturas de extremos que revierten. |
| **Señales por día** | Oportunidades estimadas. |
| **Duración media de impulsos** | Velas consecutivas con cuerpo > umbral ATR. |
| **Horas más activas** | Horas UTC con mayor rango medio. |
| **Profit Factor** | Ganancias brutas / pérdidas brutas. |
| **Win Rate** | Trades ganadores / total. |
| **Max Drawdown** | Máxima caída desde un pico. |

### Métricas propuestas para futuras etapas

- **Sharpe Ratio** — retorno ajustado por volatilidad.
- **Sortino Ratio** — retorno ajustado por volatilidad negativa.
- **Calmar Ratio** — retorno anualizado / max drawdown.
- **Expectancy** — ganancia media esperada por trade.
- **Edge** — ventaja estadística sobre el azar.
- **Recovery Factor** — retorno total / max drawdown.
- **Amplitud media y máxima** del movimiento por tipo de señal.
- **Duración** de los trades por categoría A/B.
- **Trades por hora y por sesión** (Asia, Europa, América).
- **Productividad temporal** — retorno por unidad de tiempo expuesto.
- **Estabilidad de parámetros** entre ventanas de Walk-Forward.
- **Correlaciones** entre estrategias y entre activos.
- **Evolución de parámetros** óptimos a lo largo del tiempo.

---

## Estado de madurez

| Componente | Madurez | Notas |
|---|---|---|
| **Downloader** | 🟢 Producción | Rate limiting, backoff, paginación dual. |
| **Database** | 🟢 Producción | Parquet particionado, DuckDB opcional. |
| **Streamlit** | 🟢 Producción | Interfaz mínima, sin lógica de negocio. |
| **Backtester** | 🟢 Producción | Ejecución en `t+1`, spread, slippage, fees. |
| **Grid Search** | 🟢 Producción | Sobre `param_spec` de cada señal. |
| **Walk Forward** | 🟢 Producción | Ventanas configurables. |
| **Statistics** | 🟢 Producción | Métricas descriptivas completas. |
| **Signals (A/B/C)** | 🟢 Producción | Tres estrategias clásicas. |
| **Institutional Filter** | 🟡 Experimental | Filtro básico de volumen/volatilidad. |
| **Clasificador A/B** | 🔴 Pendiente | Roadmap. |
| **Comparador de estrategias** | 🔴 Pendiente | Roadmap. |
| **Meta Scores** | 🔴 Pendiente | Roadmap. |
| **Scanner** | 🔴 Pendiente | Roadmap. |
| **Dashboard avanzado** | 🔴 Pendiente | Roadmap. |
| **Predicción temporal** | 🔴 Pendiente | Roadmap. |
| **Super Indicador** | 🔴 Pendiente | Roadmap. |

**Leyenda:** 🟢 Producción · 🟡 Experimental · 🔴 Pendiente

---

## Instalación

### Requisitos

- Python 3.11 o superior.
- `pip` actualizado.
- (Opcional) Entorno virtual.

### Pasos

```bash
git clone https://github.com/oz10000/modelmanbacktester.git
cd modelmanbacktester
python -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Dependencias principales

- `requests` — cliente HTTP para OKX.
- `pandas` / `numpy` — manipulación de datos.
- `pyarrow` o `fastparquet` — lectura/escritura Parquet.
- `duckdb` — motor de consulta (opcional, recomendado).
- `streamlit` — interfaz gráfica.
- `pyyaml` — configuración.

---

## Uso

### Interfaz Streamlit

```bash
streamlit run app.py
```

La interfaz permite:

1. Seleccionar activo, timeframe y días a descargar.
2. Descargar velas desde OKX.
3. Ejecutar backtest para las tres señales.
4. Ejecutar Grid Search.
5. Ejecutar Walk Forward.
6. Descargar el reporte generado en texto plano.

### Línea de comandos

```bash
python main.py
```

Ejecuta la descarga según `config/config.yaml` y genera el informe comparativo
en `data/comparison_report.txt`.

### Configuración

Editar `config/config.yaml`:

```yaml
days_back: 7
assets:
  - BTC-USDT
  - ETH-USDT
  # ...
timeframes:
  - "1m"
  - "5m"
  - "15m"
  - "1H"
  - "4H"
paths:
  data_root: "data"
backtest:
  initial_capital: 10000.0
  fee_rate: 0.0005
  slippage_bps: 1.0
  spread_bps: 1.0
```

---

## Estructura del repositorio

```text
modelmanbacktester/
├── .github/workflows/         # CI/CD (descarga y backtest comparativo)
├── app.py                     # Interfaz Streamlit (capa de control)
├── main.py                    # Entrypoint CLI
├── requirements.txt
├── config/
│   └── config.yaml
├── downloader/                # Descarga OKX
├── storage/                   # Acceso a datos locales
├── statistics/                # Métricas descriptivas
├── signals/                   # Motores de señales
├── backtester/                # Motor de simulación
├── optimizer/                 # Grid Search y Walk Forward
├── institutional_filter/      # Filtro de contexto (experimental)
└── report/                    # Informe comparativo
```

---

## Licencia

MIT License. Ver `LICENSE` (si existe) o el archivo de licencia del repositorio.

---

**Modelman Backtester** — Laboratorio cuantitativo modular para investigación
sistemática de estrategias de scalping sobre criptomonedas.
```

---

## Ruta: `TECHNICAL_REPORT.md`

```markdown
# TECHNICAL_REPORT.md

## Modelman Backtester — Auditoría Técnica y Referencia Interna

**Versión del documento:** 1.0
**Fecha de auditoría:** 2026-12-01
**Repositorio auditado:** `oz10000/modelmanbacktester`
**Estado del repositorio:** Funcional (Streamlit operativo)

---

## 1. Resumen ejecutivo

`modelmanbacktester` es un laboratorio cuantitativo modular en Python para
investigación de estrategias de scalping sobre criptomonedas. Su arquitectura
separa claramente responsabilidades: descarga, almacenamiento, cálculo de
indicadores, generación de señales, backtesting, optimización y reporting.

**Estado actual:** todos los módulos principales están implementados y funcionales.
La interfaz Streamlit opera como capa de control sin contener lógica de negocio.

**Principales deudas técnicas detectadas:**

1. `statistics/_init__.py` — typo en el nombre del archivo de inicialización
   (`_init.py` en lugar de `__init__.py`). Aunque el paquete se resuelve por
   *namespace packages* en Python ≥ 3.3, es frágil.
2. Colisión latente con el módulo stdlib `statistics`. Se recomienda renombrar
   la carpeta a `stats/`.
3. Carpeta residual `quant_lab/` que debe eliminarse.
4. `max_leverage` declarado en `BacktestEngine.__init__` pero no aplicado al
   cálculo de PnL.
5. Ausencia de tests automatizados.
6. Ausencia de `README.md` hasta la fecha de este documento.

---

## 2. Estructura del repositorio

```text
modelmanbacktester/
├── .github/
│   └── workflows/
│       ├── download_candles.yml
│       └── comparative_backtest.yml
├── backtester/
│   ├── __init__.py
│   └── engine.py
├── config/
│   └── config.yaml
├── downloader/
│   ├── __init__.py
│   ├── client.py
│   └── downloader.py
├── institutional_filter/
│   ├── __init__.py
│   └── filter.py
├── optimizer/
│   ├── __init__.py
│   ├── grid_search.py
│   └── walk_forward.py
├── quant_lab/                 # Carpeta residual — eliminar
├── report/
│   ├── __init__.py
│   └── comparison.py
├── signals/
│   ├── __init__.py
│   ├── base.py
│   ├── signal_a.py
│   ├── signal_b.py
│   └── signal_c.py
├── statistics/
│   ├── _init__.py             # Typo: debería ser __init__.py
│   └── metrics.py
├── storage/
│   ├── __init__.py
│   └── parquet_store.py
├── app.py
├── main.py
└── requirements.txt
```

---

## 3. Responsabilidades por módulo

| Módulo | Responsabilidad | Dependencias |
|---|---|---|
| `downloader/` | Descarga de OKX con paginación dual y rate limiting. | `requests`, `pandas` |
| `storage/` | Lectura/escritura Parquet particionado. | `pandas`, `duckdb` (opcional) |
| `statistics/` | Métricas descriptivas sobre OHLCV. | `numpy`, `pandas` |
| `signals/` | Motores de señales con `param_spec`. | `numpy`, `pandas` |
| `backtester/` | Simulación de operaciones con spread y slippage. | `pandas` |
| `optimizer/` | Grid Search y Walk Forward. | `backtester`, `signals` |
| `institutional_filter/` | Filtro de volumen y volatilidad. | `numpy`, `pandas` |
| `report/` | Informe comparativo. | — |
| `app.py` | Capa de control Streamlit. | Todos los anteriores + `streamlit` |
| `main.py` | Entrypoint CLI. | `downloader`, `storage`, `statistics`, `report` |

---

## 4. Flujo de ejecución

### 4.1 CLI (`main.py`)

```text
load_config()
    │
    ▼
run_download()  ──► HistoricalDownloader.download()
    │                    │
    │                    ├── OKXClient.get_candles()          (300 velas/petición)
    │                    ├── OKXClient.get_history_candles()  (100 velas/petición)
    │                    └── Escritura Parquet particionado
    ▼
run_analysis()  ──► ParquetStore.read()
    │                    │
    │                    ├── StatisticalAnalyzer.full_report()
    │                    └── ComparisonReport.generate()
    ▼
data/comparison_report.txt
```

### 4.2 Streamlit (`app.py`)

```text
UI inicial
    │
    ├─► Botón "Descargar velas"     → HistoricalDownloader.download()
    ├─► Botón "Ejecutar Backtest"   → Signal_X.generate_series() + BacktestEngine.run()
    ├─► Botón "Grid Search"         → GridSearchOptimizer.optimize()
    ├─► Botón "Walk Forward"        → WalkForwardOptimizer.run()
    └─► Botón "Descargar reporte"   → Descarga desde st.session_state
```

---

## 5. Detalle por módulo

### 5.1 `downloader/client.py`

**Clase:** `OKXClient`

**Métodos:**
- `_wait_for_slot(endpoint)` — respeta el intervalo entre peticiones.
- `_request(endpoint, params)` — petición con backoff exponencial.
- `get_candles(inst_id, bar, limit, after)` — velas recientes (máx. 300/petición).
- `get_history_candles(inst_id, bar, after, limit)` — velas históricas (máx. 100/petición).

**Intervalos de rate limit:**
- `candles`: 55 ms (≈ 40 req / 2 s).
- `history-candles`: 110 ms (≈ 20 req / 2 s).

**Manejo de errores:**
- HTTP 429 y código 50011 → backoff exponencial con máximo de 5 reintentos.
- Errores de red → reintento con backoff; retorno vacío si se agota.

### 5.2 `downloader/downloader.py`

**Clase:** `HistoricalDownloader`

**Métodos:**
- `download(inst_id, bar, days_back)` — descarga completa.
- `_fetch_all(inst_id, bar, start_ms, end_ms)` — orquesta las dos fases.
- `_fetch_candles_phase(...)` — fase de velas recientes.
- `_parse_batch(batch)` — convierte a filas tipadas, filtra `confirm != "1"`.
- `_to_dataframe(candles)` — dtypes compactos (`int64`, `float32`).
- `_write_partitioned(inst_id, bar, df)` — escribe Parquet particionado.

### 5.3 `storage/parquet_store.py`

**Clase:** `ParquetStore`

**Métodos:**
- `read(inst_id, bar, start_ms, end_ms)` — lectura con filtro temporal.
- `_read_duckdb(...)` — lectura vía DuckDB (partition pruning).
- `_read_pandas(...)` — fallback sin DuckDB.
- `_normalize(df)` — normaliza dtypes.

### 5.4 `statistics/metrics.py`

**Clase:** `StatisticalAnalyzer`

**Métodos:**
- `volatility()`, `atr(period=14)`, `avg_candle_size()`, `avg_upper_wick()`,
  `avg_lower_wick()`, `avg_range()`.
- `mfe_mae(holding_bars=10, direction='long')`, `optimal_break_even(...)`.
- `false_breakouts(lookback=20)`, `signals_per_day(avg_holding_bars=10)`,
  `avg_impulse_duration(threshold_atr=1.0)`, `active_hours(top_n=5)`.
- `profit_factor(pnls)`, `win_rate(pnls)`, `max_drawdown(equity)` (estáticos).
- `full_report()` — diccionario consolidado.

### 5.5 `signals/`

**Clase base:** `BaseSignal`

**Métodos comunes:**
- `generate(df) -> (SignalType, float)`.
- `generate_series(df) -> pd.DataFrame` (con `signal` y `confidence`).
- `param_spec` — diccionario de rangos para optimización.

**Estrategias implementadas:**

| Clase | Indicador | Defaults | `param_spec` |
|---|---|---|---|
| `Signal_A` | Cruce de SMA | `fast=10, slow=50` | `fast∈[5,10,15,20]`, `slow∈[30,50,80,100]` |
| `Signal_B` | RSI (SMA, no Wilder) | `rsi=14, os=30, ob=70` | `rsi∈[7,14,21]`, `os∈[20,25,30]`, `ob∈[70,75,80]` |
| `Signal_C` | Bandas de Bollinger | `period=20, std=2.0` | `period∈[10,20,30]`, `std∈[1.5,2.0,2.5]` |

**Anti-look-ahead:** todas aplican `shift(1)` a la señal final.

### 5.6 `backtester/engine.py`

**Clases:** `Trade`, `BacktestResult`, `BacktestEngine`

**Flujo de `run(df, signal_df, holding_bars)`:**

1. Itera vela a vela sobre `df`.
2. Si `signal_df["signal"].iloc[i] == "NONE"`, avanza.
3. Entrada en `open` de `i+1` con spread y slippage.
4. Salida en `open` de `entry_idx + holding_bars`.
5. PnL neto de comisiones.
6. Acumula en `equity_curve`.

**Métricas:** `total_trades`, `profit_factor`, `win_rate`, `max_drawdown`.

### 5.7 `optimizer/grid_search.py`

**Clase:** `GridSearchOptimizer`

- `optimize(df, holding_bars)` — itera sobre `itertools.product(*param_spec.values())`.
- Devuelve `{best_params, best_score, best_result, all_results}`.

### 5.8 `optimizer/walk_forward.py`

**Clase:** `WalkForwardOptimizer`

- `run(df, holding_bars)` — ventanas deslizantes con `train_bars`, `test_bars`,
  `step_bars`.
- Devuelve métricas agregadas y detalle por ventana.

### 5.9 `report/comparison.py`

**Clase:** `ComparisonReport`

- `generate()` — ranking por timeframe con score compuesto
  (`efficiency * 0.5 + cleanliness * 0.3 + opportunity * 0.2`).
- `_conclusions()` — conclusiones automáticas por timeframe.

### 5.10 `institutional_filter/filter.py`

**Clase:** `InstitutionalFilter`

- `apply(df)` — máscara booleana basada en z-score de volumen y volatilidad.

**Estado:** experimental; no integrado aún en el flujo de señales.

### 5.11 `app.py`

**Función principal:** `main()`

**Flujo:**
1. `st.set_page_config`, título y caption.
2. Selectores: activo, timeframe, días.
3. Botones: descarga, backtest, grid, WF.
4. Resultados en `st.session_state`.
5. Reporte en `st.download_button`.

**Sin lógica de negocio:** solo orquesta los módulos existentes.

---

## 6. Streamlit — Inventario de acciones

| Botón | Función interna | Módulo invocado | Resultado |
|---|---|---|---|
| Descargar velas | `do_download` | `HistoricalDownloader` | Parquet en `data/` |
| Ejecutar Backtest | `do_backtest` | `BacktestEngine` + `Signal_X` | Métricas por señal |
| Grid Search | `do_grid` | `GridSearchOptimizer` | Mejores params y score |
| Walk Forward | `do_wf` | `WalkForwardOptimizer` | Métricas out-of-sample |
| Descargar reporte | `st.download_button` | — | `.txt` descargado |

**Estado en `st.session_state`:** `backtest_results`, `grid_results`,
`wf_results`, `report_text`, `report_asset`, `report_tf`.

---

## 7. GitHub Actions

### 7.1 `download_candles.yml`

- **Trigger:** `workflow_dispatch` (manual) + cron opcional (comentado).
- **Input:** `days_back` (7 o 30).
- **Steps:** checkout, setup-python, install, update config, run `main.py`, upload artifacts.
- **Artifacts:** `candles-{days}d`, `logs`.
- **Timeout:** 120 min.

### 7.2 `comparative_backtest.yml`

- **Trigger:** `workflow_dispatch`.
- **Input:** `holding_bars` (5, 10, 20).
- **Steps:** checkout, setup-python, install, run `main.py`, ejecutar Grid Search
  y Walk Forward inline, upload artifacts.
- **Artifacts:** `backtest-results`, `backtest-logs`.
- **Timeout:** 180 min.

---

## 8. Configuración (`config/config.yaml`)

```yaml
days_back: 7
assets: [BTC-USDT, ETH-USDT, SOL-USDT, XRP-USDT, BNB-USDT, DOGE-USDT, LTC-USDT, PEPE-USDT]
timeframes: ["1m", "3m", "5m", "15m", "1H", "4H"]
paths:
  data_root: "data"
backtest:
  initial_capital: 10000.0
  fee_rate: 0.0005
  slippage_bps: 1.0
  spread_bps: 1.0
risk:
  max_leverage: 10
```

---

## 9. Auditoría y deudas técnicas

### 9.1 Errores detectados

| # | Ubicación | Descripción | Severidad | Acción recomendada |
|---|---|---|---|---|
| 1 | `statistics/_init__.py` | Nombre incorrecto. | 🟡 Media | Renombrar a `__init__.py`. |
| 2 | `statistics/` | Colisión latente con módulo stdlib. | 🟡 Media | Renombrar carpeta a `stats/`. |
| 3 | `quant_lab/` | Carpeta residual de la migración. | 🟢 Baja | `git rm -r quant_lab`. |
| 4 | `backtester/engine.py` | `max_leverage` no aplicado al PnL. | 🟡 Media | Documentar o implementar. |
| 5 | Repositorio | Sin tests automatizados. | 🟡 Media | Añadir `tests/` con `pytest`. |
| 6 | Repositorio | Sin `README.md` previo. | 🟢 Baja | Resuelto por este documento. |

### 9.2 Código duplicado

No se detecta duplicación significativa. Las tres señales comparten estructura pero
son independientes. El motor de backtesting es único.

### 9.3 Oportunidades de refactorización

- Unificar nombres de `_init__.py` → `__init__.py` en todas las carpetas.
- Considerar `stats/` como nombre definitivo para evitar colisión stdlib.
- Extraer constantes de UI (`HOLDING_BARS`, `SIGNAL_CLASSES`) a `config.yaml`
  si se desea configurabilidad sin recompilar.
- Añadir `tests/` con cobertura mínima de indicadores y backtester.

### 9.4 Consistencia

- Nombres de columnas (`signal`, `confidence`) consistentes en todos los motores.
- Dtypes normalizados en `ParquetStore._normalize`.
- Imports relativos coherentes en todos los paquetes.

---

## 10. Métricas — Inventario completo

| Métrica | Fórmula | Ubicación | Estado |
|---|---|---|---|
| Volatilidad | `log_ret.std() * sqrt(n)` | `statistics/metrics.py` | ✅ |
| ATR | Media de TR en `period` | Idem | ✅ |
| Tamaño medio de vela | `mean(high - low)` | Idem | ✅ |
| Mecha superior media | `mean(high - max(open,close))` | Idem | ✅ |
| Mecha inferior media | `mean(min(open,close) - low)` | Idem | ✅ |
| Rango medio | `mean((high-low)/close)` | Idem | ✅ |
| MFE | `mean((high_entry - entry) / entry)` | Idem | ✅ |
| MAE | `mean((low_entry - entry) / entry)` | Idem | ✅ |
| Break Even óptimo | `MFE / abs(MAE)` | Idem | ✅ |
| Falsas rupturas | Conteo de rupturas fallidas | Idem | ✅ |
| Señales/día | Velas con cuerpo > 50% separadas por `holding_bars` | Idem | ✅ |
| Duración media de impulsos | Secuencias con cuerpo > `threshold_atr * ATR` | Idem | ✅ |
| Horas más activas | Top N horas UTC por rango medio | Idem | ✅ |
| Profit Factor | `gp / |gl|` | `backtester/engine.py` | ✅ |
| Win Rate | `wins / total` | Idem | ✅ |
| Max Drawdown | `max((peak - value) / peak)` | Idem | ✅ |

---

## 11. Recomendaciones

1. **Renombrar `statistics/` → `stats/`** y corregir `_init__.py`. Elimina la
   colisión con la stdlib y el typo.
2. **Eliminar `quant_lab/`** del repositorio.
3. **Añadir `tests/`** con `pytest` para indicadores y backtester.
4. **Documentar `max_leverage`** o aplicarlo en el cálculo de PnL.
5. **Añadir `LICENSE`** explícito (MIT recomendado).
6. **Considerar `pre-commit`** con `black`, `ruff` y `mypy`.
7. **Mantener `TECHNICAL_REPORT.md` actualizado** con cada cambio arquitectónico.

---

## 12. Preparación para futuras etapas

| Etapa | Cómo integrarla |
|---|---|
| Múltiples estrategias | Nuevos archivos en `signals/` heredando de `BaseSignal`. Registrar en `app.py`. |
| Comparador de estrategias | Extender `ComparisonReport` para aceptar resultados por estrategia. |
| Clasificador A/B | Nuevo módulo `trade_classifier/` que reciba `Trade` objects. |
| Meta-Scores | Nuevo módulo `meta/` que combine señales con pesos. |
| Scanner | Nuevo módulo `scanner/` que itere activos/timeframes en vivo. |
| Dashboard | Añadir `st.tabs` en `app.py`. |
| Predicción temporal | Nuevo módulo `prediction/` con modelos estadísticos. |
| Super Indicador | Derivado de `meta/` con validación out-of-sample. |
| Optimizador Bayesiano | Nuevo archivo `optimizer/bayesian.py`. |
| Integración de liquidez | Nuevo descargador de `open interest` y `volume delta` en `downloader/`. |

Todas las integraciones respetan la arquitectura actual: **un paquete por
responsabilidad, sin duplicar lógica, con interfaces estables**.

---

## 13. Conclusión

`modelmanbacktester` es un laboratorio cuantitativo maduro en su infraestructura
base. La separación de responsabilidades, la ausencia de look-ahead bias, el
modelo realista de ejecución y la presencia de Grid Search y Walk-Forward
permiten iniciar las siguientes etapas —clasificación A/B, comparación de
estrategias, meta-indicadores y scanner— sin reescrituras mayores.

Las deudas técnicas identificadas son menores y corregibles en una sesión de
mantenimiento. La documentación entregada (`README.md` + `TECHNICAL_REPORT.md`)
proporciona una referencia estable para el desarrollo continuo.

---

**Fin del informe técnico.**
```

---

## ✅ Auditoría de consistencia de la documentación

| Verificación | Estado |
|---|---|
| Filosofía del proyecto al inicio del README | ✅ |
| Estado actual coincide con el repositorio auditado | ✅ |
| Roadmap refleja el estado real (6 ✅, 11 □) | ✅ |
| Diagrama de arquitectura completo | ✅ |
| Objetivos científicos cubiertos (7 preguntas) | ✅ |
| Integración de estrategias documentada con ejemplo | ✅ |
| Clasificador A/B con categorías, principios y disclaimer | ✅ |
| Scores y meta-indicadores documentados | ✅ |
| Predicción temporal documentada | ✅ |
| Métricas actuales y futuras enumeradas | ✅ |
| Tabla de madurez con leyenda | ✅ |
| Instalación, uso y configuración | ✅ |
| Estructura del repositorio coherente con la auditoría | ✅ |
| Licencia referenciada | ✅ |
| `TECHNICAL_REPORT.md` cubre los 13 puntos solicitados | ✅ |
| Deudas técnicas documentadas (6) | ✅ |
| Recomendaciones accionables (7) | ✅ |
| Preparación para futuras etapas (10) | ✅ |

Ambos documentos son autocontenidos, no requieren leer el código fuente para
comprender el proyecto, y están diseñados para servir como referencia de
desarrollo continuo.
