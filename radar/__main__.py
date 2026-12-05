"""Ponto de entrada: python -m radar [--demo] [--dry-run]

Fluxo: coleta (Gupy + GitHub) -> filtra e pontua -> envia ao Telegram -> grava as vagas enviadas.
"""

import argparse
import logging
import sys
from datetime import datetime, timezone

from radar import estado, filtros, telegram
from radar.configuracao import RAIZ, ErroDeConfiguracao, carregar_preferencias, carregar_segredos
from radar.fontes import github, gupy
from radar.rede import ErroDeFonte, criar_sessao

ARQUIVO_DE_ESTADO = RAIZ / "dados" / "vagas_enviadas.json"
log = logging.getLogger("radar")


def coletar(sessao, busca: dict, github_token: str | None):
    """Consulta cada fonte de forma isolada: se uma cair, as outras continuam."""
    fontes = {
        gupy.NOME: lambda: gupy.buscar(sessao, busca["termos_gupy"]),
        github.NOME: lambda: github.buscar(sessao, busca["repositorios_github"], busca["publicadas_nos_ultimos_dias"], github_token),
    }
    vagas, falhas = [], []
    for nome, buscar in fontes.items():
        try:
            encontradas = buscar()
            log.info("%s: %d vagas coletadas", nome, len(encontradas))
            vagas += encontradas
        except ErroDeFonte as erro:
            log.error("%s indisponível: %s", nome, erro)
            falhas.append(f"{nome}: {erro}")
    return vagas, falhas, len(falhas) == len(fontes)


def executar(demo: bool, dry_run: bool) -> int:
    preferencias = carregar_preferencias()
    segredos = carregar_segredos(exigir_telegram=not dry_run)
    busca, perfil, envio = preferencias["busca"], preferencias["perfil"], preferencias["envio"]
    sessao = criar_sessao()

    vagas, falhas, todas_falharam = coletar(sessao, busca, segredos.github_token)
    if todas_falharam:
        log.error("todas as fontes falharam")

    vistas = estado.carregar(ARQUIVO_DE_ESTADO)
    ignorar = set() if demo else set(vistas)
    aprovadas, descartes = filtros.selecionar(vagas, perfil, busca["publicadas_nos_ultimos_dias"], ignorar)
    log.info("aprovadas: %d | descartes: %s", len(aprovadas), dict(descartes))

    limite = envio["vagas_no_modo_demonstracao"] if demo else envio["max_vagas_por_execucao"]
    selecionadas = aprovadas[:limite]
    titulo = "Radar de Vagas (demonstração)" if demo else "Radar de Vagas: novas oportunidades"
    mensagens = telegram.montar_mensagens(selecionadas, envio["vagas_por_mensagem"], titulo) if selecionadas else []
    if falhas:
        mensagens.append("⚠️ <b>Radar de Vagas</b>: fonte(s) com problema nesta execução\n" + "\n".join(f"• {f}" for f in falhas))

    if dry_run:
        for mensagem in mensagens:
            print(mensagem, end="\n\n" + "-" * 40 + "\n\n")
        return 1 if todas_falharam else 0

    try:
        for mensagem in mensagens:
            telegram.enviar(sessao, segredos.telegram_token, segredos.telegram_chat_id, mensagem)
    except telegram.ErroDeEnvio as erro:
        # Não grava o estado: as vagas serão tentadas de novo na próxima execução.
        log.error("envio falhou, estado não atualizado: %s", erro)
        return 1
    log.info("%d mensagem(ns) enviada(s) ao Telegram", len(mensagens))

    if not demo:
        agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
        vistas.update({vaga.id: agora for vaga in selecionadas})
        estado.salvar(ARQUIVO_DE_ESTADO, vistas, envio["dias_para_lembrar_vagas_vistas"])
    return 1 if todas_falharam else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Radar de vagas de IA e estágio com alertas no Telegram")
    parser.add_argument("--demo", action="store_true", help="reenvia as melhores vagas, ignorando o histórico, sem gravar estado")
    parser.add_argument("--dry-run", action="store_true", help="mostra as mensagens no terminal em vez de enviar")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        sys.exit(executar(demo=args.demo, dry_run=args.dry_run))
    except ErroDeConfiguracao as erro:
        log.error("configuração inválida: %s", erro)
        sys.exit(2)


if __name__ == "__main__":
    main()
