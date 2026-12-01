"""
Paquete de optimización de modelmanbacktester.

Exporta Grid Search y Walk-Forward. El __init__ NO debe importar
submódulos que dependan a su vez de este paquete, para evitar
imports circulares.
"""

from .grid_search import GridSearchOptimizer
from .walk_forward import WalkForwardOptimizer

__all__ = ["GridSearchOptimizer", "WalkForwardOptimizer"]
