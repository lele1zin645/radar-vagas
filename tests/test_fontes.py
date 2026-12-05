import pytest
import requests

from radar.fontes import github, gupy
from radar.rede import ErroDeFonte
from tests.conftest import RespostaFalsa, SessaoFalsa


def test_gupy_converte_remove_repetidas_e_encerradas(carregar_fixture):
    sessao = SessaoFalsa({"gupy.io": RespostaFalsa(200, carregar_fixture("gupy.json"))})
    vagas = gupy.buscar(sessao, ["estágio dados", "estágio ia"])
    assert len(vagas) == 5
    assert "gupy:1004" not in {v.id for v in vagas}
    eldorado = vagas[0]
    assert eldorado.id == "gupy:12859750"
    assert eldorado.modelo == "remoto" and eldorado.local == "Remoto"
    assert eldorado.nivel == "estágio"
    assert vagas[1].modelo == "híbrido" and vagas[1].nivel == "estágio"


def test_github_le_local_empresa_e_ignora_pull_request(carregar_fixture):
    sessao = SessaoFalsa({"api.github.com": RespostaFalsa(200, carregar_fixture("github.json"))})
    vagas = github.buscar(sessao, ["backend-br/vagas"], dias=7, token="tkn")
    assert len(vagas) == 3
    startup = vagas[2]
    assert startup.local == "Remoto" and startup.empresa == "StartupZ"
    assert startup.nivel == "estágio" and startup.modelo == "remoto"
    assert sessao.chamadas[0][1]["headers"]["Authorization"] == "Bearer tkn"


def test_erro_http_vira_erro_de_fonte():
    sessao = SessaoFalsa({"gupy.io": RespostaFalsa(503, {})})
    with pytest.raises(ErroDeFonte, match="HTTP 503"):
        gupy.buscar(sessao, ["dados"])


def test_timeout_vira_erro_de_fonte():
    sessao = SessaoFalsa({"api.github.com": requests.Timeout()})
    with pytest.raises(ErroDeFonte, match="Timeout"):
        github.buscar(sessao, ["backend-br/vagas"], dias=7)
