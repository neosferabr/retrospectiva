"""Lê o resumo por post (JSON) e normaliza os campos. Aceita nomes de campo alternativos."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


class DadosInsuficientes(ValueError):
    pass


@dataclass
class Post:
    quando: datetime | None
    tem_hora: bool
    formato: str
    curtidas: int | None
    sinais: list = field(default_factory=list)  # hashtags + termos, como vieram
    criador: str | None = None


def _data(v):
    """(datetime, tem_hora). Hora 00:00:00 conta como "sem hora": é o preenchimento padrão."""
    if not v:
        return None, False
    s = str(v).strip().replace("T", " ").replace("Z", "")
    try:
        d = datetime.fromisoformat(s[:19])
    except ValueError:
        return None, False
    return d, len(s) > 10 and (d.hour, d.minute, d.second) != (0, 0, 0)


def _lista(v):
    if v is None:
        return []
    if isinstance(v, str):
        return [p for p in v.replace(",", " ").split() if p]
    return [str(x) for x in v if x]


def carregar(caminho) -> list:
    dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    brutos = dados.get("posts", []) if isinstance(dados, dict) else dados
    posts, vistos = [], set()
    for r in brutos:
        if not isinstance(r, dict):
            continue
        mid = r.get("media_id")
        if mid is not None:
            if mid in vistos:
                continue
            vistos.add(mid)
        quando, hora = _data(r.get("post_creation_time") or r.get("created_at") or r.get("data"))
        if r.get("is_carousel"):
            formato = "carrossel"
        else:
            formato = str(r.get("post_type") or r.get("media_type") or "post").lower()
        c = r.get("like_count")
        posts.append(Post(
            quando=quando, tem_hora=hora, formato=formato,
            curtidas=int(c) if isinstance(c, (int, float)) and not isinstance(c, bool) else None,
            sinais=_lista(r.get("hashtags")) + _lista(r.get("terms")),
            criador=str(r["creator_id"]) if r.get("creator_id") is not None else None,
        ))
    return posts
