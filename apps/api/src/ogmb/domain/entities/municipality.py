from __future__ import annotations

import unicodedata


def normalize_text(value: str) -> str:
    """Remove acentos e converte para minúsculas para busca tolerante."""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_only = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return ascii_only.lower().strip()


def classify_porte_estrato(populacao: int) -> str:
    """Estratificação obrigatória ESPEC RF02: pequeno <= 20k, medio <= 100k, grande > 100k."""
    if populacao <= 20_000:
        return "pequeno"
    if populacao <= 100_000:
        return "medio"
    return "grande"
