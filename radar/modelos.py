"""Modelo único de vaga, usado por todas as fontes depois da normalização."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Vaga:
    id: str                      # único entre fontes, ex.: "gupy:123" ou "github:backend-br/vagas#456"
    titulo: str
    empresa: str
    local: str
    modelo: str                  # "remoto", "híbrido", "presencial" ou "não informado"
    nivel: str                   # "estágio", "júnior", "trainee", "pleno", "sênior" ou "não informado"
    link: str
    publicada_em: datetime
    fonte: str                   # nome legível da origem, ex.: "Gupy"
    etiquetas: list[str] = field(default_factory=list)
    pontuacao: int = 0           # preenchida pelos filtros; maior = mais aderente ao perfil
