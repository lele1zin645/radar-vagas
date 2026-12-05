"""Carrega o config.yaml (preferências) e as variáveis de ambiente (segredos)."""

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent


class ErroDeConfiguracao(Exception):
    """Configuração ausente ou inválida; a execução não pode continuar."""


@dataclass
class Segredos:
    telegram_token: str | None
    telegram_chat_id: str | None
    github_token: str | None


def carregar_preferencias(caminho: Path = RAIZ / "config.yaml") -> dict:
    try:
        preferencias = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as erro:
        raise ErroDeConfiguracao(f"não foi possível ler {caminho.name}: {erro}") from erro

    for secao in ("busca", "perfil", "envio"):
        if not isinstance(preferencias.get(secao), dict):
            raise ErroDeConfiguracao(f"a seção '{secao}' está faltando em {caminho.name}")
    return preferencias


def carregar_segredos(exigir_telegram: bool) -> Segredos:
    load_dotenv(RAIZ / ".env")
    segredos = Segredos(
        telegram_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID") or None,
        github_token=os.getenv("GITHUB_TOKEN") or None,
    )
    if exigir_telegram and not (segredos.telegram_token and segredos.telegram_chat_id):
        raise ErroDeConfiguracao("defina TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID no .env ou nos Secrets do GitHub")
    return segredos
