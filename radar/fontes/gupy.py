"""Fonte Gupy: API pública do portal de vagas (portal.gupy.io), sem autenticação."""

from datetime import datetime, timezone

from radar.modelos import Vaga
from radar.rede import obter_json
from radar.texto import classificar_nivel

URL_BUSCA = "https://portal.gupy.io/api/job-search/jobs"
NOME = "Gupy"

MODELOS = {"remote": "remoto", "hybrid": "híbrido", "on-site": "presencial"}
NIVEIS_POR_TIPO = {
    "vacancy_type_internship": "estágio",
    "vacancy_type_trainee": "trainee",
    "vacancy_type_apprentice": "aprendiz",
}


def converter(item: dict) -> Vaga:
    """Transforma um item do JSON da Gupy no modelo Vaga."""
    modelo = MODELOS.get(item.get("workplaceType"), "não informado")
    cidade_estado = ", ".join(p for p in (item.get("city"), item.get("state")) if p)
    nivel = NIVEIS_POR_TIPO.get(item.get("type")) or classificar_nivel(item.get("name", ""))
    return Vaga(
        id=f"gupy:{item['id']}",
        titulo=item.get("name", "").strip(),
        empresa=item.get("careerPageName", "não informada").strip(),
        local="Remoto" if modelo == "remoto" else (cidade_estado or "não informado"),
        modelo=modelo,
        nivel=nivel,
        link=item.get("jobUrl", ""),
        publicada_em=datetime.fromisoformat(item["publishedDate"].replace("Z", "+00:00")),
        fonte=NOME,
    )


def inscricoes_abertas(item: dict, agora: datetime) -> bool:
    prazo = item.get("applicationDeadline")
    return not prazo or datetime.fromisoformat(prazo.replace("Z", "+00:00")) >= agora


def buscar(sessao, termos: list[str], limite_por_termo: int = 100) -> list[Vaga]:
    """Faz uma busca por termo e junta os resultados sem repetir vagas, ignorando as já encerradas."""
    agora = datetime.now(timezone.utc)
    vagas: dict[str, Vaga] = {}
    for termo in termos:
        resposta = obter_json(sessao, URL_BUSCA, params={"jobName": termo, "limit": limite_por_termo, "offset": 0})
        for item in resposta.get("data", []):
            if inscricoes_abertas(item, agora):
                vaga = converter(item)
                vagas.setdefault(vaga.id, vaga)
    return list(vagas.values())
