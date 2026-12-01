"""
Informe comparativo entre activos y timeframes.
Responde objetivamente a las preguntas de selección de activo
basándose exclusivamente en las estadísticas calculadas.
"""

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class ComparisonReport:
    def __init__(self, analyses: Dict[str, Dict[str, Any]]):
        """
        `analyses`: { "BTC-USDT": { "1m": <full_report>, ... }, ... }
        """
        self.analyses = analyses

    def generate(self) -> str:
        lines = []
        lines.append("=" * 80)
        lines.append("INFORME COMPARATIVO DE ACTIVOS PARA SCALPING")
        lines.append("=" * 80)

        for tf in self._timeframes():
            lines.append(f"\n--- Timeframe: {tf} ---\n")
            for i, (asset, metrics) in enumerate(self._ranking_for_timeframe(tf), 1):
                lines.append(f"{i}. {asset}")
                lines.append(f"   Volatilidad: {metrics['volatility']:.4f}")
                lines.append(f"   ATR: {metrics['atr']:.4f}")
                lines.append(f"   Rango medio: {metrics['avg_range']:.4f}")
                lines.append(f"   MFE medio (LONG): {metrics['mfe_long']:.4f}")
                lines.append(f"   MAE medio (LONG): {metrics['mae_long']:.4f}")
                lines.append(f"   Break Even óptimo (LONG): {metrics['optimal_be_long']:.4f}")
                lines.append(f"   Falsas rupturas: {metrics['false_breakouts']}")
                lines.append(f"   Señales/día: {metrics['signals_per_day']:.2f}")
                lines.append(
                    f"   Duración media de impulsos: {metrics['avg_impulse_duration']:.2f} velas"
                )
                lines.append(f"   Horas más activas (UTC): {metrics['active_hours']}")
                lines.append("")

        lines.append(self._conclusions())
        return "\n".join(lines)

    def _timeframes(self) -> List[str]:
        tfs = set()
        for asset_data in self.analyses.values():
            tfs.update(asset_data.keys())
        return sorted(tfs)

    def _ranking_for_timeframe(self, tf: str) -> List[tuple]:
        candidates = []
        for asset, tf_data in self.analyses.items():
            if tf not in tf_data:
                continue
            m = tf_data[tf]
            mfe = max(m["mfe_long"], 0.0)
            mae = abs(m["mae_long"]) + 1e-9
            efficiency = mfe / mae
            cleanliness = 1.0 / (1.0 + m["false_breakouts"])
            opportunity = min(m["signals_per_day"] / 10.0, 2.0)
            score = efficiency * 0.5 + cleanliness * 0.3 + opportunity * 0.2
            candidates.append((asset, m, score))
        candidates.sort(key=lambda x: x[2], reverse=True)
        return [(a, m) for a, m, _ in candidates]

    def _conclusions(self) -> str:
        lines = []
        lines.append("\n" + "=" * 80)
        lines.append("CONCLUSIONES AUTOMÁTICAS")
        lines.append("=" * 80)
        for tf in self._timeframes():
            ranking = self._ranking_for_timeframe(tf)
            if not ranking:
                continue
            best = ranking[0]
            least_noise = min(ranking, key=lambda x: x[1]["false_breakouts"])
            best_be = max(ranking, key=lambda x: x[1]["optimal_be_long"])
            most_opps = max(ranking, key=lambda x: x[1]["signals_per_day"])
            lines.append(f"\nTimeframe {tf}:")
            lines.append(f"  • Mejor activo global: {best[0]}")
            lines.append(
                f"  • Menos falsas rupturas: {least_noise[0]} "
                f"({least_noise[1]['false_breakouts']})"
            )
            lines.append(
                f"  • Break Even más eficiente: {best_be[0]} "
                f"(ratio {best_be[1]['optimal_be_long']:.2f})"
            )
            lines.append(
                f"  • Más oportunidades/día: {most_opps[0]} "
                f"({most_opps[1]['signals_per_day']:.2f})"
            )
        lines.append(
            "\nNota: conclusiones basadas exclusivamente en estadísticas históricas."
        )
        return "\n".join(lines)
