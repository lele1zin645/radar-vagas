"""Memória das vagas já enviadas, guardada em JSON para não repetir alertas."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def carregar(caminho: Path) -> dict[str, str]:
    """Devolve {id_da_vaga: data_do_envio}. Arquivo ausente ou corrompido vira memória vazia."""
    try:
        return json.loads(caminho.read_text(encoding="utf-8")).get("vistas", {})
    except (OSError, ValueError):
        return {}


def salvar(caminho: Path, vistas: dict[str, str], dias_para_lembrar: int) -> None:
    """Grava a memória descartando registros mais antigos que o prazo, para o arquivo não crescer sem limite."""
    limite = datetime.now(timezone.utc) - timedelta(days=dias_para_lembrar)
    recentes = {id_: data for id_, data in vistas.items() if datetime.fromisoformat(data) >= limite}
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps({"vistas": dict(sorted(recentes.items()))}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
