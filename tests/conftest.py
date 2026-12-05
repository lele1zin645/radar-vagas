import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


class RespostaFalsa:
    def __init__(self, status_code=200, corpo=None):
        self.status_code = status_code
        self._corpo = corpo

    def json(self):
        if self._corpo is None:
            raise ValueError("sem JSON")
        return self._corpo


class SessaoFalsa:
    """Imita requests.Session devolvendo respostas pré-definidas por trecho de URL."""

    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.chamadas = []

    def _responder(self, url, **kwargs):
        self.chamadas.append((url, kwargs))
        for trecho, resposta in self.respostas.items():
            if trecho in url:
                if isinstance(resposta, Exception):
                    raise resposta
                return resposta
        raise AssertionError(f"URL inesperada: {url}")

    get = _responder
    post = _responder


@pytest.fixture
def carregar_fixture():
    return lambda nome: json.loads((FIXTURES / nome).read_text(encoding="utf-8"))
