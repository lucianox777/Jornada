"""Política de espera para clientes de entrega e consulta Jornada."""
import random
import re
import time
from urllib.error import HTTPError


class RetryDeferred(Exception):
    """A solicitação precisa de uma tentativa posterior."""


def open_with_retry(opener, request, timeout, *, sleep=time.sleep, jitter=random.random):
    total_wait = 0.0
    for attempt in range(4):
        try:
            return opener.open(request, timeout=timeout)
        except HTTPError as exc:
            if exc.code != 429:
                raise
            with exc:
                header = (exc.headers.get("Retry-After", "60") if exc.headers else "60").strip()
                if not re.fullmatch(r"[0-9]{1,9}", header):
                    raise RetryDeferred("Retry-After inválido") from exc
                wait = int(header) + jitter()
                if attempt == 3 or total_wait + wait > 180:
                    raise RetryDeferred("Limite de espera por cota atingido") from exc
            sleep(wait)
            total_wait += wait
