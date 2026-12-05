from datetime import datetime, timezone

import yaml

from radar.configuracao import RAIZ
from radar.fontes import github, gupy
from radar.filtros import selecionar
from radar.texto import classificar_nivel, contem_termo

PERFIL = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))["perfil"]
AGORA = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def _vagas(carregar_fixture):
    return ([gupy.converter(i) for i in carregar_fixture("gupy.json")["data"] if gupy.inscricoes_abertas(i, AGORA)]
            + [github.converter(i, "backend-br/vagas") for i in carregar_fixture("github.json") if "pull_request" not in i])


def test_seleciona_apenas_vagas_aderentes(carregar_fixture):
    aprovadas, descartes = selecionar(_vagas(carregar_fixture), PERFIL, dias=7, ja_vistas=set(), agora=AGORA)
    titulos = [v.titulo for v in aprovadas]
    # Empate em pontuação (7) é desempatado pela vaga mais recente.
    assert titulos == [
        "Estágio em Ciência de Dados",
        "[Remoto] Estágio em Python e IA na StartupZ",
        "Estágio em Análise de Dados e IA",
    ]
    assert descartes["termo excluído"] == 2          # cientista sênior e founding senior
    assert descartes["presencial fora da região"] == 1  # híbrido em São Paulo
    assert descartes["pouco aderente"] == 2           # farmácia e full cycle


def test_ignora_vagas_ja_enviadas(carregar_fixture):
    aprovadas, descartes = selecionar(_vagas(carregar_fixture), PERFIL, 7, {"gupy:12859750"}, AGORA)
    assert "gupy:12859750" not in {v.id for v in aprovadas}
    assert descartes["já enviada antes"] == 1


def test_ia_nao_casa_com_farmacia():
    assert not contem_termo("Estágio em Farmácia", "ia")
    assert contem_termo("Dados e IA", "ia")


def test_classifica_nivel_sem_acento():
    assert classificar_nivel("Desenvolvedor JUNIOR") == "júnior"
    assert classificar_nivel("Estagiária de dados") == "estágio"
    assert classificar_nivel("Analista") == "não informado"
    assert classificar_nivel("Engenheiro(a) de Dados Pl. - Brasil") == "pleno"
