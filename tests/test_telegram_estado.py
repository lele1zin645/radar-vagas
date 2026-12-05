import json
from datetime import datetime, timedelta, timezone

import pytest

from radar import estado, telegram
from radar.modelos import Vaga
from tests.conftest import RespostaFalsa, SessaoFalsa


def _vaga(n, titulo="Estágio <IA> & Dados"):
    return Vaga(f"gupy:{n}", titulo, "Empresa", "Remoto", "remoto", "estágio", "https://x.io/?a=1&b=2",
                datetime(2026, 12, 4, tzinfo=timezone.utc), "Gupy", pontuacao=7)


def test_mensagem_escapa_html_e_divide_em_blocos():
    mensagens = telegram.montar_mensagens([_vaga(i) for i in range(5)], vagas_por_mensagem=2, titulo="Radar")
    assert len(mensagens) == 3
    assert "Radar</b> · 5 vaga(s)" in mensagens[0]
    assert "Estágio &lt;IA&gt; &amp; Dados" in mensagens[0]
    assert "a=1&amp;b=2" in mensagens[0]
    assert mensagens[2].startswith("<b>5.")


def test_envio_recusado_lanca_erro():
    sessao = SessaoFalsa({"api.telegram.org": RespostaFalsa(401, {"ok": False, "description": "Unauthorized"})})
    with pytest.raises(telegram.ErroDeEnvio, match="401: Unauthorized"):
        telegram.enviar(sessao, "token", "123", "oi")


def test_estado_descarta_registros_antigos(tmp_path):
    caminho = tmp_path / "vistas.json"
    agora = datetime.now(timezone.utc)
    estado.salvar(caminho, {"novo": agora.isoformat(), "velho": (agora - timedelta(days=90)).isoformat()}, 60)
    assert set(estado.carregar(caminho)) == {"novo"}


def test_estado_corrompido_vira_memoria_vazia(tmp_path):
    caminho = tmp_path / "vistas.json"
    caminho.write_text("{quebrado")
    assert estado.carregar(caminho) == {}
