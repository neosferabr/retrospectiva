"""Parser do "Baixar suas informações" do Instagram (formato JSON).

Lê só três coisas, e só de você:
  - posts salvos     (saved_posts.json)
  - posts curtidos   (liked_posts.json)
  - coleções         (saved_collections.json)

A exportação traz o @ de quem publicou e a data em que você salvou/curtiu.
Não traz legenda, foto nem comentários, e o parser não tenta buscar nada
na internet. Tudo acontece no seu computador.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import PurePosixPath

from . import abrir_zip_ou_pasta


@dataclass
class Item:
    quando: datetime
    conta: str
    tipo: str  # salvo | curtido
    colecao: str | None = None


@dataclass
class ExportInstagram:
    itens: list = field(default_factory=list)
    colecoes: dict = field(default_factory=dict)  # nome -> quantidade


def _conserta(s):
    """O Instagram exporta UTF-8 como latin-1 escapado (Ã© no lugar de é)."""
    if not isinstance(s, str):
        return s
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def _timestamp(obj):
    """Primeiro timestamp encontrado em qualquer nível do registro."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "timestamp" and isinstance(v, (int, float)) and v > 0:
                return v / 1000 if v > 1e12 else v
        for v in obj.values():
            t = _timestamp(v)
            if t:
                return t
    elif isinstance(obj, list):
        for v in obj:
            t = _timestamp(v)
            if t:
                return t
    return None


ROTULOS_USUARIO = {"username", "nome de usuário", "nome de usuario", "usuário", "usuario", "owner", "autor"}


def _conta(reg):
    t = reg.get("title")
    if isinstance(t, str) and t.strip() and t.lower() not in {"collection", "coleção", "colecao"}:
        return _conserta(t.strip().lstrip("@"))
    for lv in reg.get("label_values", []) or []:
        if str(lv.get("label", "")).lower() in ROTULOS_USUARIO and lv.get("value"):
            return _conserta(str(lv["value"]).lstrip("@"))
    smd = reg.get("string_map_data") or {}
    for v in smd.values():
        if isinstance(v, dict) and v.get("value") and " " not in str(v["value"]):
            return _conserta(str(v["value"]).lstrip("@"))
    return "desconhecido"


def _registros(dados):
    if isinstance(dados, list):
        return dados
    if isinstance(dados, dict):
        for v in dados.values():
            if isinstance(v, list):
                return v
    return []


def _ler_colecoes(regs, exp: ExportInstagram):
    atual = None
    for reg in regs:
        titulo = str(reg.get("title", "")).lower()
        smd = reg.get("string_map_data") or {}
        if titulo in {"collection", "coleção", "colecao"}:
            for k, v in smd.items():
                if k.lower() in {"name", "nome"} and isinstance(v, dict):
                    atual = _conserta(v.get("value") or "").strip() or None
            if atual:
                exp.colecoes.setdefault(atual, 0)
            continue
        if atual:
            exp.colecoes[atual] = exp.colecoes.get(atual, 0) + 1
            t = _timestamp(reg)
            if t:
                exp.itens.append(Item(datetime.fromtimestamp(t), _conta(reg), "colecao", atual))


def ler(caminho) -> ExportInstagram:
    exp = ExportInstagram()
    for nome, dados in abrir_zip_ou_pasta(caminho):
        base = PurePosixPath(nome.replace("\\", "/")).name.lower()
        if not base.endswith(".json"):
            continue
        tipo = None
        if base.startswith("saved_posts"):
            tipo = "salvo"
        elif base.startswith("liked_posts"):
            tipo = "curtido"
        elif base.startswith("saved_collections"):
            tipo = "colecoes"
        if not tipo:
            continue
        try:
            regs = _registros(json.loads(dados.decode("utf-8")))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if tipo == "colecoes":
            _ler_colecoes(regs, exp)
            continue
        for reg in regs:
            if not isinstance(reg, dict):
                continue
            t = _timestamp(reg)
            if not t:
                continue
            exp.itens.append(Item(datetime.fromtimestamp(t), _conta(reg), tipo))
    if not exp.itens:
        raise ValueError(
            "Não achei saved_posts.json nem liked_posts.json. Peça a exportação em JSON "
            "(Central de Contas › Suas informações › Baixar suas informações)."
        )
    return exp
