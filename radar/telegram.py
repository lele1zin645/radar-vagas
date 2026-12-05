"""Formata as vagas e envia pela Bot API do Telegram (HTTPS, token na URL)."""

from html import escape

import requests

from radar.modelos import Vaga
from radar.rede import TIMEOUT_SEGUNDOS

URL_ENVIO = "https://api.telegram.org/bot{token}/sendMessage"
LIMITE_DE_CARACTERES = 4096


class ErroDeEnvio(Exception):
    """O Telegram recusou a mensagem ou não respondeu."""


def formatar_vaga(numero: int, vaga: Vaga) -> str:
    detalhes = " · ".join(p for p in (vaga.local, vaga.modelo, vaga.nivel) if p and p != "não informado")
    return (
        f"<b>{numero}. {escape(vaga.titulo)}</b>\n"
        f"🏢 {escape(vaga.empresa)}\n"
        f"📍 {escape(detalhes)}\n"
        f"⭐ {vaga.pontuacao} · {escape(vaga.fonte)} · {vaga.publicada_em:%d/%m}\n"
        f'🔗 <a href="{escape(vaga.link, quote=True)}">Ver vaga</a>'
    )


def montar_mensagens(vagas: list[Vaga], vagas_por_mensagem: int, titulo: str) -> list[str]:
    """Divide as vagas em blocos; cada bloco vira uma mensagem dentro do limite do Telegram."""
    mensagens = []
    for inicio in range(0, len(vagas), vagas_por_mensagem):
        bloco = vagas[inicio:inicio + vagas_por_mensagem]
        cabecalho = f"🎯 <b>{escape(titulo)}</b> · {len(vagas)} vaga(s)\n\n" if inicio == 0 else ""
        corpo = "\n\n".join(formatar_vaga(inicio + i + 1, v) for i, v in enumerate(bloco))
        mensagens.append((cabecalho + corpo)[:LIMITE_DE_CARACTERES])
    return mensagens


def enviar(sessao, token: str, chat_id: str, texto: str) -> None:
    try:
        resposta = sessao.post(
            URL_ENVIO.format(token=token),
            json={"chat_id": chat_id, "text": texto, "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=TIMEOUT_SEGUNDOS,
        )
    except requests.RequestException as erro:
        raise ErroDeEnvio(f"falha de rede ao falar com o Telegram: {erro.__class__.__name__}") from erro

    # O Telegram responde {"ok": false, "description": "..."} nos erros 4xx.
    try:
        corpo = resposta.json()
    except ValueError:
        corpo = {}
    if resposta.status_code != 200 or not corpo.get("ok"):
        raise ErroDeEnvio(f"Telegram respondeu HTTP {resposta.status_code}: {corpo.get('description', 'sem detalhes')}")
