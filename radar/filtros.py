"""Regras que decidem quais vagas interessam e em que ordem aparecem."""

from collections import Counter
from datetime import datetime, timedelta, timezone

from radar.modelos import Vaga
from radar.texto import contem_termo, normalizar


def pontuar(vaga: Vaga, termos_de_interesse: dict[str, int]) -> int:
    texto = " ".join([vaga.titulo, *vaga.etiquetas])
    return sum(peso for termo, peso in termos_de_interesse.items() if contem_termo(texto, termo))


def local_aceito(vaga: Vaga, locais_aceitos: list[str]) -> bool:
    if vaga.modelo in ("remoto", "não informado"):
        return True
    return any(contem_termo(vaga.local, local) for local in locais_aceitos)


def selecionar(vagas: list[Vaga], perfil: dict, dias: int, ja_vistas: set[str], agora: datetime | None = None):
    """Aplica os filtros em sequência e devolve (vagas aprovadas, motivos de descarte)."""
    agora = agora or datetime.now(timezone.utc)
    limite = agora - timedelta(days=dias)
    niveis = {normalizar(n) for n in perfil["niveis_aceitos"]}
    descartes = Counter()
    aprovadas = []

    for vaga in vagas:
        vaga.pontuacao = pontuar(vaga, perfil["termos_de_interesse"])
        if vaga.id in ja_vistas:
            descartes["já enviada antes"] += 1
        elif vaga.publicada_em < limite:
            descartes["antiga"] += 1
        elif any(contem_termo(vaga.titulo, termo) for termo in perfil["termos_excluidos"]):
            descartes["termo excluído"] += 1
        elif normalizar(vaga.nivel) not in niveis:
            descartes[f"nível {vaga.nivel}"] += 1
        elif not local_aceito(vaga, perfil["locais_presenciais_aceitos"]):
            descartes["presencial fora da região"] += 1
        elif vaga.pontuacao < perfil["pontuacao_minima"]:
            descartes["pouco aderente"] += 1
        else:
            aprovadas.append(vaga)

    aprovadas.sort(key=lambda v: (v.pontuacao, v.publicada_em), reverse=True)
    return aprovadas, descartes
