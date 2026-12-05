"""Normalização dos sinais (hashtags e termos) e filtro de temas sensíveis.

O filtro reaproveita o léxico do pipeline do WhatsApp (retrospectiva.guardrails):
uma única fonte de verdade. Sinal sensível nunca vira tema, rótulo nem item de lista.
"""
from __future__ import annotations

import unicodedata
from functools import lru_cache

from retrospectiva import guardrails as g

# dinheiro fica de fora do bloqueio: "investimentos" e "negócios" são interesses legítimos.
BLOQUEADAS = frozenset(g.SEMPRE) | {"religiao", "alcool", "saude_luto", "brigas"}


def chave(sinal: str) -> str:
    """Forma canônica: minúsculas, sem '#', sem acento só em letras latinas (preserva kana, hangul, árabe...)."""
    s = unicodedata.normalize("NFKC", str(sinal)).casefold().lstrip("#").strip()
    s = "".join(c for c in s if c.isalnum() or c == "_")
    return g.sem_acento(s) if _so_latino(s) else s


def _so_latino(s: str) -> bool:
    return all(ord(c) < 0x250 or c.isdigit() or c == "_" for c in s)


@lru_cache(maxsize=100_000)
def sensivel(k: str) -> bool:
    """Verdadeiro se o sinal cai numa categoria sensível (inclusive colado: 'politicabrasil')."""
    texto = k.replace("_", " ")
    if g.categorias(texto) & BLOQUEADAS:
        return True
    cat = g.contem_em_identificador(k)
    return bool(cat) and cat in BLOQUEADAS


def rotulo(k: str) -> str:
    """Rótulo legível a partir do sinal (a pessoa pode sobrescrever com um arquivo de rótulos)."""
    t = k.replace("_", " ")
    return t[:1].upper() + t[1:] if t.isascii() else t
