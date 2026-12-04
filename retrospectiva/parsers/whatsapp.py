"""Parser da exportação de conversas do WhatsApp (Android e iPhone, pt-BR e en).

Formatos suportados (exemplos):

    Android:  25/12/2025 14:32 - Ana: bom dia!
              25/12/2025, 14:32 - Ana: bom dia!
    iPhone:   [25/12/2025, 14:32:10] Ana: bom dia!
              [25/12/25 14:32:10] Ana: bom dia!
    Inglês:   12/25/25, 2:32 PM - Ana: good morning

Mensagens de várias linhas são juntadas. Mensagens de sistema (criou o grupo,
adicionou, criptografia...) são descartadas. Mídias viram contagem, nunca
conteúdo: o parser não abre fotos, áudios nem documentos.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import ler_texto

INVISIVEIS = dict.fromkeys(map(ord, "‎‏‪‫‬‭‮ ﻿⁨⁩"), None)

_DATA = r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s*([AaPp]\.?\s?[Mm]\.?)?"
RE_IOS = re.compile(r"^\[" + _DATA + r"\]\s+(.*)$")
RE_ANDROID = re.compile(r"^" + _DATA + r"\s+[-–]\s+(.*)$")

SISTEMA = re.compile(
    r"(criptografia de ponta a ponta|end-to-end encrypted|criou o grupo|created group|"
    r"adicionou|added|saiu$|left$|removeu|removed|mudou (o nome|a descrição|a imagem|o assunto)|"
    r"changed (the subject|this group|the group)|entrou usando|joined using|"
    r"agora é admin|now an admin|mensagens temporárias|disappearing messages|"
    r"código de segurança|security code)",
    re.I,
)

TIPOS = [
    ("apagada", re.compile(r"^(mensagem apagada|esta mensagem foi apagada|você apagou esta mensagem|this message was deleted|you deleted this message)", re.I)),
    ("audio", re.compile(r"(áudio ocultado|audio omitted|<anexado: [^>]*\.(opus|m4a|mp3|aac)>|-AUDIO-|\.opus \(arquivo anexado\))", re.I)),
    ("figurinha", re.compile(r"(figurinha omitida|sticker omitted|<anexado: [^>]*\.webp>|-STICKER-)", re.I)),
    ("documento", re.compile(r"(documento omitido|document omitted|<anexado: [^>]*\.(pdf|docx?|xlsx?|pptx?|csv|zip)>|\.pdf \(arquivo anexado\))", re.I)),
    ("midia", re.compile(r"(<m[íi]dia oculta>|<media omitted>|imagem ocultada|image omitted|v[íi]deo ocultado|video omitted|gif omitido|gif omitted|<anexado: [^>]*>|\(arquivo anexado\)|^null$|-PHOTO-|-VIDEO-)", re.I)),
    ("ligacao", re.compile(r"^(chamada de (voz|vídeo) perdida|missed (voice|video) call)", re.I)),
]

RE_EDITADA = re.compile(r"\s*<(mensagem editada|this message was edited)>\s*$", re.I)


@dataclass
class Mensagem:
    quando: datetime
    autor: str
    texto: str
    tipo: str = "texto"  # texto | audio | midia | figurinha | documento | apagada | ligacao


def _ordem_data(linhas) -> str:
    """Descobre se a exportação usa dia/mês ou mês/dia."""
    dm = md = 0
    for ln in linhas[:5000]:
        m = RE_IOS.match(ln) or RE_ANDROID.match(ln)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12:
            dm += 1
        elif b > 12:
            md += 1
    return "md" if md > dm else "dm"


def _datahora(g, ordem: str) -> datetime:
    a, b, ano, h, mi, s, ampm = g
    dia, mes = (int(a), int(b)) if ordem == "dm" else (int(b), int(a))
    ano = int(ano)
    if ano < 100:
        ano += 2000
    h = int(h)
    if ampm:
        p = ampm.lower().replace(".", "").replace(" ", "")
        if p == "pm" and h < 12:
            h += 12
        if p == "am" and h == 12:
            h = 0
    return datetime(ano, mes, dia, h, int(mi), int(s or 0))


def _classificar(texto: str) -> str:
    t = texto.strip()
    for nome, rx in TIPOS:
        if rx.search(t):
            return nome
    return "texto"


def parse(conteudo: str) -> list[Mensagem]:
    linhas = conteudo.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    limpas = [ln.translate(INVISIVEIS).replace(" ", " ") for ln in linhas]
    ordem = _ordem_data(limpas)
    msgs: list[Mensagem] = []
    atual: Mensagem | None = None

    for bruta, ln in zip(linhas, limpas):
        m = RE_IOS.match(ln) or RE_ANDROID.match(ln)
        if not m:
            if atual is not None and ln.strip():
                atual.texto += "\n" + ln
            continue
        corpo = m.group(8)
        try:
            quando = _datahora(m.groups()[:7], ordem)
        except ValueError:
            atual = None
            continue
        if ": " not in corpo:
            atual = None  # mensagem de sistema sem autor
            continue
        autor, texto = corpo.split(": ", 1)
        autor = autor.strip().lstrip("~").strip()
        # No iPhone, mensagens de sistema vêm com marca invisível antes do texto
        if SISTEMA.search(texto) and ("‎" in bruta and bruta.find("‎") > bruta.find("]")):
            atual = None
            continue
        if SISTEMA.search(texto) and len(texto) < 120 and texto.lower().startswith(("as mensagens", "messages and calls")):
            atual = None
            continue
        texto = RE_EDITADA.sub("", texto)
        atual = Mensagem(quando=quando, autor=autor, texto=texto, tipo=_classificar(texto))
        msgs.append(atual)

    # reclassifica textos que viraram multilinha
    for msg in msgs:
        if msg.tipo == "texto":
            msg.tipo = _classificar(msg.texto)
    return msgs


RE_NOME_ARQ = re.compile(r"(?:conversa do whatsapp com|whatsapp chat with|whatsapp chat -)\s*(.+?)(?:\.txt|\.zip)?$", re.I)


def nome_do_arquivo(caminho: Path) -> str | None:
    m = RE_NOME_ARQ.search(Path(caminho).name)
    if m:
        return m.group(1).strip()
    return None


def ler(caminho) -> list[Mensagem]:
    return parse(ler_texto(Path(caminho)))
