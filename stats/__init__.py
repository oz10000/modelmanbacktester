"""
Paquete de análisis estadístico de modelmanbacktester.

Este __init__.py se deja intencionalmente SIN imports para:
1. Evitar import circular con `stats.metrics`.
2. Permitir `from stats.metrics import StatisticalAnalyzer` de forma directa.
3. Aislar el paquete de la ejecución de sus submodules.
"""
