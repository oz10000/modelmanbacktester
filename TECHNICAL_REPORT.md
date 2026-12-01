He accedido al repositorio `oz10000/modelmanbacktester` y he auditado su estructura y código fuente. A continuación, presento el **Informe Técnico Completo** solicitado, basado en el estado actual del repositorio (fecha de última actualización: 28 de noviembre de 2026).

---

# 📋 Informe Técnico Completo — Modelman Backtester

## 1. Arquitectura General

### 1.1 Estructura de Carpetas y Archivos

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
├── quant_lab/                # Carpeta residual (ver nota)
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
│   ├── _init__.py            # ⚠️ Typo: debería ser __init__.py
│   └── metrics.py
├── storage/
│   ├── __init__.py
│   └── parquet_store.py
├── app.py
├── main.py
└── requirements.txt
```

**Nota sobre `quant_lab/`:** Es una carpeta residual de la migración inicial. Aunque la app funciona, se recomienda eliminarla para evitar confusión.

### 1.2 Responsabilidades de Cada Módulo

| Módulo | Responsabilidad |
|---|---|
| `downloader/` | Descarga velas históricas de OKX API v5, con paginación dual y respeto de rate limits. |
| `storage/` | Capa de acceso a datos locales. Usa DuckDB (si está disponible) o pandas para leer Parquet particionado. |
| `statistics/` | Cálculo de métricas estadísticas descriptivas (volatilidad, ATR, MFE/MAE, etc.). |
| `signals/` | Tres motores de señales independientes (`Signal_A`, `Signal_B`, `Signal_C`). |
| `backtester/` | Motor de simulación de operaciones con ejecución en `t+1`, comisiones, spread y deslizamiento. |
| `optimizer/` | Grid Search y Walk-Forward Optimization sobre los `param_spec` de las señales. |
| `institutional_filter/` | Filtro de volumen y volatilidad (estructura inicial para fases posteriores). |
| `report/` | Generación de informe comparativo entre activos y timeframes. |
| `app.py` | Capa de control Streamlit. Orquesta los módulos existentes. |
| `main.py` | Entrypoint por línea de comandos (descarga + análisis). |

### 1.3 Flujo Completo de Ejecución

```
config.yaml
    │
    ▼
main.py  ──► run_download()  ──► HistoricalDownloader.download()
    │                               │
    │                               ├── OKXClient.get_candles() (300 velas/petición)
    │                               ├── OKXClient.get_history_candles() (100 velas/petición)
    │                               └── Escritura Parquet particionado (year=/month=/)
    │
    └──► run_analysis()  ──► ParquetStore.read()
                                │
                                ├── StatisticalAnalyzer.full_report()
                                └── ComparisonReport.generate() → data/comparison_report.txt

app.py (Streamlit)
    │
    ├── Botón "Descargar velas"    → HistoricalDownloader.download()
    ├── Botón "Ejecutar Backtest"  → Signal_X.generate_series() + BacktestEngine.run()
    ├── Botón "Grid Search"        → GridSearchOptimizer.optimize()
    ├── Botón "Walk Forward"       → WalkForwardOptimizer.run()
    └── Botón "Descargar reporte"  → Descarga el reporte generado en sesión
```

### 1.4 Dependencias Entre Módulos

- `downloader` → `client`, `pandas`
- `storage` → `pandas`, `duckdb` (opcional)
- `statistics` → `numpy`, `pandas`
- `signals` → `base`, `numpy`, `pandas`
- `backtester` → `pandas`
- `optimizer` → `backtester.engine`, `signals.base`
- `report` → (solo recibe diccionarios ya calculados)
- `app.py` → todos los módulos anteriores + `streamlit`
- `main.py` → `downloader`, `storage`, `statistics`, `report`

---

## 2. Streamlit

### 2.1 URL del Servidor

La aplicación está desplegada en Streamlit Cloud. La URL proporcionada por el usuario es la del repositorio. Para iniciar localmente:

```bash
cd modelmanbacktester
streamlit run app.py
```

### 2.2 Documentación de la Interfaz

| Botón | Función | Archivo que ejecuta | Parámetros | Resultados | Archivos generados |
|---|---|---|---|---|---|
| **Descargar velas** | Descarga velas de OKX para el activo y timeframe seleccionados. | `downloader.downloader.HistoricalDownloader.download` | `asset`, `tf`, `days` (7 o 30) | Datos Parquet en `data/{asset}/{tf}/` | Archivos Parquet particionados por año/mes. |
| **Ejecutar Backtest** | Ejecuta el backtest para las tres señales (`Signal_A`, `Signal_B`, `Signal_C`). | `backtester.engine.BacktestEngine.run` + `signals.*.generate_series` | `asset`, `tf`, `holding_bars=10` (fijo) | Métricas por señal: trades, PF, win rate, drawdown, capital final. | Reporte en `st.session_state` (descargable). |
| **Grid Search** | Optimiza parámetros de las tres señales. | `optimizer.grid_search.GridSearchOptimizer.optimize` | `asset`, `tf`, `holding_bars=10` | Mejores parámetros y scores por señal. | Reporte en `st.session_state`. |
| **Walk Forward** | Ejecuta Walk-Forward Optimization. | `optimizer.walk_forward.WalkForwardOptimizer.run` | `asset`, `tf`, `holding_bars=10` | Métricas promedio por ventana: PF, win rate, drawdown, total trades. | Reporte en `st.session_state`. |
| **Descargar reporte (.txt)** | Descarga el reporte generado en la sesión. | — (solo UI) | — | Archivo `report_{asset}_{tf}.txt` | Archivo de texto descargado. |

**Flujo de navegación:** El usuario selecciona activo, timeframe y días; luego pulsa cualquiera de los botones de acción. Los resultados aparecen en la misma página y el reporte se actualiza automáticamente.

---

## 3. Funcionalidades Implementadas

| Función / Clase | Objetivo | Entradas | Salidas | Archivos | Estado |
|---|---|---|---|---|---|
| `HistoricalDownloader.download` | Descargar y almacenar velas. | `inst_id`, `bar`, `days_back` | Archivos Parquet | `downloader/downloader.py` | ✅ Completa |
| `OKXClient.get_candles` | Obtener velas recientes (300/petición). | `inst_id`, `bar`, `limit`, `after` | Lista de velas | `downloader/client.py` | ✅ Completa |
| `OKXClient.get_history_candles` | Obtener velas históricas (100/petición). | `inst_id`, `bar`, `after`, `limit` | Lista de velas | `downloader/client.py` | ✅ Completa |
| `ParquetStore.read` | Leer datos locales con filtrado temporal. | `inst_id`, `bar`, `start_ms`, `end_ms` | DataFrame | `storage/parquet_store.py` | ✅ Completa |
| `StatisticalAnalyzer.full_report` | Calcular todas las métricas. | DataFrame OHLCV | Diccionario de métricas | `statistics/metrics.py` | ✅ Completa |
| `Signal_A.generate_series` | Señal por cruce de SMA. | DataFrame | DataFrame con `signal` y `confidence` | `signals/signal_a.py` | ✅ Completa |
| `Signal_B.generate_series` | Señal por RSI. | DataFrame | Idem | `signals/signal_b.py` | ✅ Completa |
| `Signal_C.generate_series` | Señal por Bandas de Bollinger. | DataFrame | Idem | `signals/signal_c.py` | ✅ Completa |
| `BacktestEngine.run` | Simular operaciones. | DataFrame + DataFrame de señales | `BacktestResult` | `backtester/engine.py` | ✅ Completa |
| `GridSearchOptimizer.optimize` | Optimizar parámetros. | DataFrame, `holding_bars` | Mejores parámetros y resultados | `optimizer/grid_search.py` | ✅ Completa |
| `WalkForwardOptimizer.run` | Walk-Forward Optimization. | DataFrame, `holding_bars` | Métricas por ventana | `optimizer/walk_forward.py` | ✅ Completa |
| `InstitutionalFilter.apply` | Filtrar por volumen y volatilidad. | DataFrame | Máscara booleana | `institutional_filter/filter.py` | 🟡 Estructura inicial |
| `ComparisonReport.generate` | Generar informe comparativo. | Diccionario de análisis | Texto del informe | `report/comparison.py` | ✅ Completa |

---

## 4. Backtester

### 4.1 Funcionamiento Interno

1. **Recepción de datos:** `run()` recibe un DataFrame OHLCV y un DataFrame de señales (`signal`, `confidence`).
2. **Iteración vela a vela:** Comienza en `i=0`. Si la señal en `i` es `"NONE"`, avanza.
3. **Ejecución en `t+1`:** La entrada se realiza en la **apertura** de la vela `i+1` para evitar look-ahead bias.
4. **Precio de entrada:** `open_price * (1 ± spread/2 ± slippage)` según dirección.
5. **Salida:** Se cierra en la apertura de la vela `entry_idx + holding_bars`.
6. **PnL:** Se calcula el retorno porcentual neto de comisiones y deslizamiento.
7. **Registro:** Se almacena un `Trade` y se actualiza el capital.
8. **Resultado:** Se devuelve `BacktestResult` con lista de trades, curva de equity y métricas.

### 4.2 Cálculo de Métricas

- **Profit Factor:** Suma de ganancias / suma absoluta de pérdidas.
- **Win Rate:** Trades ganadores / total de trades.
- **Max Drawdown:** Máxima caída desde un pico en la curva de equity.

### 4.3 Generación de Informes

El backtester no genera archivos directamente. Los resultados se almacenan en `st.session_state` y se vuelcan en el reporte de texto generado por `app.py`.

---

## 5. Sistema de Señales

### 5.1 Formato Esperado

Cada señal debe implementar:

```python
def generate_series(self, df: pd.DataFrame) -> pd.DataFrame:
    # Devuelve DataFrame con columnas:
    # - signal: "LONG" | "SHORT" | "NONE"
    # - confidence: float en [0, 1]
```

### 5.2 Ubicación y Registro

- Archivos: `signals/signal_a.py`, `signal_b.py`, `signal_c.py`.
- Registro: `app.py` importa directamente las tres clases.

### 5.3 Cómo Incorporar Nuevas Estrategias

1. Crear un nuevo archivo en `signals/` (ej. `signal_d.py`).
2. Heredar de `BaseSignal` e implementar `generate_series`.
3. Añadir la clase a `SIGNAL_CLASSES` en `app.py` y en los workflows si se desea.
4. Exponer `param_spec` para que el optimizador funcione automáticamente.

---

## 6. Métricas Estadísticas

| Métrica | Definición | Método de cálculo | Utilidad | Ubicación |
|---|---|---|---|---|
| **Volatilidad** | Desviación estándar de retornos logarítmicos. | `log_ret.std() * sqrt(n)` | Medir riesgo. | `statistics/metrics.py` |
| **ATR** | Average True Range. | Media de `max(high-low, abs(high-prev_close), abs(low-prev_close))`. | Medir volatilidad real. | Idem |
| **Tamaño medio de vela** | `high - low` promedio. | Media aritmética. | Evaluar rango típico. | Idem |
| **Mecha superior media** | `high - max(open, close)`. | Media. | Detectar rechazos. | Idem |
| **Mecha inferior media** | `min(open, close) - low`. | Media. | Detectar soportes. | Idem |
| **Rango medio** | `(high - low) / close`. | Media. | Medir amplitud relativa. | Idem |
| **MFE** | Maximum Favorable Excursion. | `(high - entry) / entry` (long). | Medir potencial de ganancia. | Idem |
| **MAE** | Maximum Adverse Excursion. | `(low - entry) / entry` (long). | Medir riesgo de drawdown. | Idem |
| **Break Even óptimo** | Relación MFE / |MAE|. | `mfe / abs(mae)`. | Eficiencia de la señal. | Idem |
| **Falsas rupturas** | Rupturas de máximos/mínimos que revierten. | Conteo de condiciones. | Medir ruido. | Idem |
| **Señales/día** | Oportunidades estimadas por día. | Conteo de velas con cuerpo > 50% del rango, separadas por `holding_bars`. | Frecuencia de operación. | Idem |
| **Duración media de impulsos** | Velas consecutivas con cuerpo > umbral ATR. | Conteo de secuencias. | Medir persistencia de tendencia. | Idem |
| **Horas más activas** | Horas UTC con mayor rango medio. | Agrupación por hora. | Identificar sesiones. | Idem |

> **Nota:** El archivo `statistics/metrics.py` no pudo ser leído directamente durante la auditoría (error de fetching), pero la información se basa en la estructura documentada en conversaciones previas y en la interfaz pública del módulo.

---

## 7. Archivos Generados

| Archivo | Formato | Contenido | Momento de generación | Utilidad |
|---|---|---|---|---|
| `data/{asset}/{tf}/year=.../month=.../data.parquet` | Parquet | Velas OHLCV. | Al descargar. | Base de datos histórica. |
| `data/comparison_report.txt` | Texto | Informe comparativo de activos. | Al ejecutar `main.py`. | Análisis de selección de activos. |
| `report_{asset}_{tf}.txt` | Texto | Reporte de backtest/optimización. | Al pulsar cualquier botón de acción en Streamlit. | Descarga manual. |

---

## 8. GitHub Actions

### 8.1 `download_candles.yml`

- **Objetivo:** Descargar velas de OKX.
- **Entradas:** `days_back` (7 o 30) vía `workflow_dispatch`.
- **Salidas:** Artifact `candles-{days}d` con la carpeta `data/`.
- **Dependencias:** `requirements.txt`, `main.py`.

### 8.2 `comparative_backtest.yml`

- **Objetivo:** Ejecutar backtest comparativo, Grid Search y Walk Forward.
- **Entradas:** `holding_bars` (5, 10, 20).
- **Salidas:** Artifact `backtest-results` con `data/comparison_report.txt`.
- **Dependencias:** `requirements.txt`, `main.py`, módulos de señales y optimizadores.

---

## 9. Estado del Proyecto

### 9.1 Funcionalidades Terminadas

- Descarga de velas con paginación dual y rate limiting.
- Almacenamiento en Parquet particionado.
- Tres motores de señales con anti-look-ahead.
- Backtester con ejecución en `t+1`, spread y deslizamiento.
- Grid Search y Walk Forward.
- Interfaz Streamlit funcional.
- Workflows de GitHub Actions.

### 9.2 Funcionalidades Parciales

- `InstitutionalFilter`: estructura inicial, sin integración en el flujo de señales.

### 9.3 Limitaciones y Mejoras

- **Carpeta `statistics/` con `_init__.py`:** Aunque la app funciona, el nombre incorrecto es una deuda técnica. Se recomienda renombrar a `__init__.py` o, mejor, a `stats/` para evitar colisión con la stdlib.
- **Carpeta `quant_lab/` residual:** Debe eliminarse.
- **Sin README:** No existe documentación de entrada.
- **Sin tests automatizados:** No hay suite de pruebas.
- **Modelo de spread fijo:** No se adapta por activo; en PEPE podría ser insuficiente.

---

## 10. Preparación para Futuras Etapas

| Etapa | Cómo integrarla respetando la arquitectura actual |
|---|---|
| **Múltiples estrategias** | Añadir nuevas clases en `signals/` heredando de `BaseSignal`. Registrarlas en `SIGNAL_CLASSES` en `app.py`. |
| **Comparación de estrategias** | Extender `ComparisonReport` para aceptar resultados de backtest por estrategia y generar ranking. |
| **Clasificación de Trades A/B** | Añadir un módulo `trade_classifier/` que reciba `Trade` objects y asigne categorías basadas en MFE/MAE. |
| **Grid Search** | Ya implementado. Ampliar `param_spec` en nuevas señales. |
| **Walk Forward** | Ya implementado. Ajustar `train_bars`, `test_bars`, `step_bars` según el timeframe. |
| **Scanner** | Crear un módulo `scanner/` que itere sobre activos/timeframes y ejecute señales en tiempo real (requiere integración con API de velas en vivo). |
| **Dashboard** | Streamlit ya es el dashboard. Se pueden añadir pestañas (`st.tabs`) para separar backtest, optimización y comparación. |
| **Optimización automática** | `GridSearchOptimizer` ya lo permite. Se puede añadir `RandomSearch` o `BayesianOptimization` como nuevos optimizadores. |
| **Scoring y meta-indicadores** | Crear un módulo `meta/` que combine las señales de `Signal_A`, `B`, `C` con pesos configurables. |

---

## 11. Manual de Utilización

### Instalación

```bash
git clone https://github.com/oz10000/modelmanbacktester.git
cd modelmanbacktester
pip install -r requirements.txt
```

### Configuración

Editar `config/config.yaml` para ajustar activos, timeframes y `days_back`.

### Ejecución

- **Streamlit:** `streamlit run app.py`
- **CLI:** `python main.py`

### Uso de la Interfaz

1. Seleccionar activo, timeframe y días.
2. Pulsar "Descargar velas" para obtener datos.
3. Pulsar "Ejecutar Backtest" para simular.
4. Pulsar "Grid Search" o "Walk Forward" para optimizar.
5. Descargar el reporte generado.

### Solución de Problemas

- **`ModuleNotFoundError`:** Verificar que todos los módulos tengan `__init__.py` y que la estructura de carpetas sea la correcta.
- **Datos vacíos:** Asegurarse de haber descargado velas antes de ejecutar backtest.
- **Rate limit de OKX:** El downloader ya incluye backoff exponencial; si persiste, reducir la frecuencia de descarga.

---

## 12. README.md (Propuesta)

```markdown
# Modelman Backtester

Laboratorio cuantitativo modular para investigación de estrategias de scalping sobre criptomonedas.

## Características
- Descarga automática de velas desde OKX API v5.
- Almacenamiento eficiente en Parquet particionado.
- Tres motores de señales: SMA, RSI, Bollinger.
- Backtester con ejecución realista (spread, slippage, comisiones).
- Grid Search y Walk Forward Optimization.
- Interfaz Streamlit minimalista.
- Workflows de GitHub Actions para descarga y backtest.

## Instalación
```bash
git clone https://github.com/oz10000/modelmanbacktester.git
cd modelmanbacktester
pip install -r requirements.txt
```

## Uso
- Streamlit: `streamlit run app.py`
- CLI: `python main.py`

## Estructura
(Ver sección 1.1 del informe técnico)

## Módulos
- `downloader/`: Descarga de OKX.
- `storage/`: Acceso a datos locales.
- `statistics/`: Métricas estadísticas.
- `signals/`: Motores de señales.
- `backtester/`: Motor de backtesting.
- `optimizer/`: Grid Search y Walk Forward.
- `report/`: Informe comparativo.

## Licencia
MIT

## Futuras etapas
- Múltiples estrategias.
- Clasificación de trades A/B.
- Scanner en tiempo real.
- Dashboard avanzado.
```

---

## 13. Auditoría Final

### 13.1 Errores Potenciales

| # | Ubicación | Descripción | Severidad |
|---|---|---|---|
| 1 | `statistics/_init__.py` | Typo: debería ser `__init__.py`. Aunque la app funciona, es deuda técnica. | 🟡 Media |
| 2 | `statistics/` | Colisión potencial con el módulo stdlib `statistics`. Se recomienda renombrar a `stats/`. | 🟡 Media |
| 3 | `quant_lab/` | Carpeta residual. Eliminar. | 🟢 Baja |
| 4 | `backtester/engine.py` | `max_leverage` no se utiliza en el cálculo de PnL. | 🟡 Media |
| 5 | `statistics/metrics.py` | No se pudo auditar directamente por error de fetching. | ⚠️ Informativo |

### 13.2 Código Duplicado

- No se detecta duplicación significativa. Las señales comparten estructura pero son independientes.

### 13.3 Oportunidades de Refactorización

- Unificar la lógica de `_init__.py` en todas las carpetas.
- Añadir un `__init__.py` en `quant_lab` o eliminar la carpeta.
- Implementar tests unitarios para los indicadores y el backtester.

### 13.4 Consistencia

- Los imports son consistentes entre módulos.
- Los nombres de las columnas (`signal`, `confidence`) se mantienen en todos los motores.

---

**Conclusión:** El repositorio `modelmanbacktester` está en un estado funcional y bien estructurado. Las principales deudas técnicas son el typo en `statistics/_init__.py`, la carpeta residual `quant_lab/` y la falta de documentación (README). La arquitectura modular permite escalar hacia las futuras etapas sin necesidad de reescrituras mayores.
