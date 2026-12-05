"""Sessão HTTP compartilhada com timeout e novas tentativas automáticas."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT_SEGUNDOS = 15


class ErroDeFonte(Exception):
    """Falha ao consultar uma fonte externa (rede, timeout ou HTTP 4xx/5xx)."""


def criar_sessao() -> requests.Session:
    # Repete até 3 vezes em erros temporários (429 e 5xx), esperando 1s, 2s e 4s.
    tentativas = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
        raise_on_status=False,
    )
    sessao = requests.Session()
    sessao.mount("https://", HTTPAdapter(max_retries=tentativas))
    sessao.headers["User-Agent"] = "radar-vagas/1.0 (+https://github.com/lele1zin645/radar-vagas)"
    return sessao


def obter_json(sessao: requests.Session, url: str, **kwargs):
    """GET que devolve JSON ou lança ErroDeFonte com uma mensagem clara."""
    try:
        resposta = sessao.get(url, timeout=TIMEOUT_SEGUNDOS, **kwargs)
    except requests.RequestException as erro:
        raise ErroDeFonte(f"falha de rede em {url}: {erro.__class__.__name__}") from erro

    if resposta.status_code >= 400:
        raise ErroDeFonte(f"HTTP {resposta.status_code} em {url}")

    try:
        return resposta.json()
    except ValueError as erro:
        raise ErroDeFonte(f"resposta não é JSON em {url}") from erro
