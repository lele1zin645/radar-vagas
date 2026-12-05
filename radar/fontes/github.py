"""Fonte GitHub: vagas publicadas como issues em repositórios da comunidade (API REST v3)."""

import re
from datetime import datetime, timedelta, timezone

from radar.modelos import Vaga
from radar.rede import obter_json
from radar.texto import classificar_nivel, normalizar

URL_ISSUES = "https://api.github.com/repos/{repo}/issues"
NOME = "GitHub"

MODELOS_POR_ETIQUETA = {"remoto": "remoto", "hibrido": "híbrido", "presencial": "presencial"}
LOCAL_NO_TITULO = re.compile(r"^\s*\[([^\]]+)\]")
EMPRESA_NO_TITULO = re.compile(r"\s(?:na|no|at|@)\s+(.+)$", re.IGNORECASE)


def _modelo(etiquetas: list[str]) -> str:
    for etiqueta in etiquetas:
        modelo = MODELOS_POR_ETIQUETA.get(normalizar(etiqueta))
        if modelo:
            return modelo
    return "não informado"


def converter(item: dict, repo: str) -> Vaga:
    """Transforma uma issue no modelo Vaga, lendo local e empresa do título."""
    titulo = item["title"].strip()
    etiquetas = [etiqueta["name"] for etiqueta in item.get("labels", [])]
    local = LOCAL_NO_TITULO.search(titulo)
    empresa = EMPRESA_NO_TITULO.search(titulo)
    modelo = _modelo(etiquetas)
    return Vaga(
        id=f"github:{repo}#{item['number']}",
        titulo=titulo,
        empresa=empresa.group(1).strip() if empresa else "não informada",
        local=local.group(1).strip() if local else ("Remoto" if modelo == "remoto" else "não informado"),
        modelo=modelo,
        nivel=classificar_nivel(" ".join(etiquetas), titulo),
        link=item["html_url"],
        publicada_em=datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")),
        fonte=f"{NOME} ({repo})",
        etiquetas=etiquetas,
    )


def buscar(sessao, repositorios: list[str], dias: int, token: str | None = None) -> list[Vaga]:
    """Lista as issues abertas recentes de cada repositório. O token é opcional, mas
    sem ele a API limita a 60 requisições por hora."""
    cabecalhos = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    desde = (datetime.now(timezone.utc) - timedelta(days=dias)).strftime("%Y-%m-%dT%H:%M:%SZ")

    vagas = []
    for repo in repositorios:
        itens = obter_json(
            sessao,
            URL_ISSUES.format(repo=repo),
            params={"state": "open", "per_page": 100, "since": desde},
            headers=cabecalhos,
        )
        vagas += [converter(item, repo) for item in itens if "pull_request" not in item]
    return vagas
