"""Parser da agenda de contatos: .vcf (iPhone/Android/Google) ou .csv (Google Contatos).

Lê apenas nome, telefones, empresa e aniversário. Campos de observação (NOTE),
endereço e e-mail são ignorados de propósito: não entram nem na memória.
"""

from __future__ import annotations

import csv
import io
import quopri
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import ler_texto


@dataclass
class Contato:
    nome: str = ""
    telefones: list = field(default_factory=list)
    empresa: str = ""
    aniversario: date | None = None


def _qp(valor: str, params: str) -> str:
    if "QUOTED-PRINTABLE" in params.upper():
        try:
            return quopri.decodestring(valor.encode("latin-1")).decode("utf-8", errors="replace")
        except Exception:
            return valor
    return valor


def _data(valor: str):
    v = valor.strip()
    m = re.match(r"^(?:--|(\d{4})-?)?(\d{2})-?(\d{2})", v)
    if not m:
        return None
    ano = int(m.group(1)) if m.group(1) else 1904
    try:
        return date(ano, int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def parse_vcf(texto: str) -> list[Contato]:
    # desdobra linhas continuadas (RFC 6350) e soft line breaks do quoted-printable
    texto = texto.replace("\r\n", "\n")
    texto = re.sub(r"=\n", "", texto)
    texto = re.sub(r"\n[ \t]", "", texto)
    contatos, atual = [], None
    for ln in texto.split("\n"):
        if ln.upper().startswith("BEGIN:VCARD"):
            atual = Contato()
            continue
        if ln.upper().startswith("END:VCARD"):
            if atual is not None:
                contatos.append(atual)
            atual = None
            continue
        if atual is None or ":" not in ln:
            continue
        chave, valor = ln.split(":", 1)
        nome_campo = chave.split(";")[0].split(".")[-1].upper()
        if nome_campo == "FN":
            atual.nome = _qp(valor, chave).strip()
        elif nome_campo == "N" and not atual.nome:
            partes = [p for p in _qp(valor, chave).split(";") if p]
            atual.nome = " ".join(reversed(partes[:2])).strip()
        elif nome_campo == "TEL":
            atual.telefones.append(valor.strip())
        elif nome_campo == "ORG":
            atual.empresa = _qp(valor, chave).replace(";", " ").strip()
        elif nome_campo == "BDAY":
            atual.aniversario = _data(valor)
    return contatos


def parse_csv(texto: str) -> list[Contato]:
    leitor = csv.DictReader(io.StringIO(texto))
    contatos = []
    for linha in leitor:
        lw = {k.lower().strip(): (v or "").strip() for k, v in linha.items() if k}
        nome = lw.get("name") or lw.get("nome") or " ".join(
            x for x in (lw.get("first name") or lw.get("given name") or lw.get("nome próprio"),
                        lw.get("last name") or lw.get("family name") or lw.get("sobrenome")) if x)
        tels = [v for k, v in lw.items() if ("phone" in k or "telefone" in k) and "value" in k or k in {"telefone", "phone", "celular"}]
        tels = [t for v in tels for t in v.split(":::") if t.strip()]
        empresa = lw.get("organization name") or lw.get("organization 1 - name") or lw.get("empresa") or ""
        aniv = _data(lw.get("birthday") or lw.get("aniversário") or "")
        contatos.append(Contato(nome=nome.strip(), telefones=tels, empresa=empresa, aniversario=aniv))
    return contatos


def ler(caminho) -> list[Contato]:
    caminho = Path(caminho)
    texto = ler_texto(caminho, preferir=(".vcf", ".csv"))
    if "BEGIN:VCARD" in texto.upper():
        return parse_vcf(texto)
    return parse_csv(texto)
