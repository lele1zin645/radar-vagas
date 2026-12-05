"""Funções de texto compartilhadas pelas fontes e pelos filtros."""

import re
import unicodedata

# A ordem importa: o primeiro padrão encontrado define o nível.
PADROES_DE_NIVEL = [
    ("estágio", r"\bestagi|\bintern(ship)?\b"),
    ("trainee", r"\btrainee\b"),
    ("júnior", r"\bjunior\b|\bjr\b"),
    ("pleno", r"\bpleno\b|\bpl\b|\bmid[- ]?level\b"),
    ("sênior", r"\bsenior\b|\bsr\b|\bespecialista\b|\blead\b|\bhead\b|\bcto\b|\bprincipal\b"),
]


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar 'Júnior' com 'junior'."""
    sem_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acentos.lower()


def classificar_nivel(*textos: str) -> str:
    alvo = normalizar(" ".join(textos))
    for nivel, padrao in PADROES_DE_NIVEL:
        if re.search(padrao, alvo):
            return nivel
    return "não informado"


def contem_termo(texto: str, termo: str) -> bool:
    """Busca por palavra inteira, para 'ia' não casar com 'farmácia'."""
    return re.search(rf"\b{re.escape(normalizar(termo))}\b", normalizar(texto)) is not None
