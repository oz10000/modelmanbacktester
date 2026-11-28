"""
Cliente HTTP para la API pública v5 de OKX.
Gestiona rate limits diferenciados, reintentos con backoff exponencial
y errores transitorios.

Verificado contra documentación oficial:
- candles: 40 req/2s, máx. 300 velas/petición, hasta 1,440 recientes.
- history-candles: 20 req/2s, máx. 100 velas/petición.
- Código 50011 = HTTP 429 (rate limit).
"""
import time
import logging
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

BASE_URL = "https://www.okx.com/api/v5"

_INTERVALS = {
    "candles": 0.055,          # 55 ms (margen sobre 50 ms -> 40 req/2s)
    "history-candles": 0.11,   # 110 ms (margen sobre 100 ms -> 20 req/2s)
}

_MAX_RETRIES = 5
_BASE_DELAY = 1.0


class OKXClient:
    def __init__(self, session: Optional[requests.Session] = None):
        self.session = session or requests.Session()
        self._last_request: Dict[str, float] = {}

    def _wait_for_slot(self, endpoint: str) -> None:
        interval = _INTERVALS.get(endpoint, 0.11)
        last = self._last_request.get(endpoint, 0.0)
        elapsed = time.time() - last
        if elapsed < interval:
            time.sleep(interval - elapsed)
        self._last_request[endpoint] = time.time()

    def _request(self, endpoint: str, params: Dict[str, Any]) -> List[List[str]]:
        url = f"{BASE_URL}/market/{endpoint}"
        delay = _BASE_DELAY

        for attempt in range(1, _MAX_RETRIES + 1):
            self._wait_for_slot(endpoint)
            try:
                resp = self.session.get(url, params=params, timeout=15)
                if resp.status_code == 429:
                    logger.warning("Rate limit (%s). Reintento %d/%d en %.1fs",
                                   endpoint, attempt, _MAX_RETRIES, delay)
                    time.sleep(delay)
                    delay = min(delay * 2, 60.0)
                    continue

                resp.raise_for_status()
                payload = resp.json()

                if payload.get("code") != "0":
                    if payload.get("code") == "50011":
                        logger.warning("Rate limit 50011. Reintentando...")
                        time.sleep(delay)
                        delay = min(delay * 2, 60.0)
                        continue
                    logger.error("Error API OKX (%s): %s", endpoint, payload.get("msg"))
                    return []

                return payload.get("data", [])

            except requests.exceptions.RequestException as exc:
                logger.warning("Error de red en %s (intento %d/%d): %s",
                               endpoint, attempt, _MAX_RETRIES, exc)
                if attempt == _MAX_RETRIES:
                    logger.error("Se agotaron los reintentos para %s", endpoint)
                    return []
                time.sleep(delay)
                delay = min(delay * 2, 60.0)

        return []

    def get_candles(self, inst_id: str, bar: str, limit: int = 300,
                    after: Optional[int] = None) -> List[List[str]]:
        params: Dict[str, Any] = {
            "instId": inst_id,
            "bar": bar,
            "limit": str(min(limit, 300)),
        }
        if after is not None:
            params["after"] = str(after)
        return self._request("candles", params)

    def get_history_candles(self, inst_id: str, bar: str, after: int,
                            limit: int = 100) -> List[List[str]]:
        params = {
            "instId": inst_id,
            "bar": bar,
            "after": str(after),
            "limit": str(min(limit, 100)),
        }
        return self._request("history-candles", params)
