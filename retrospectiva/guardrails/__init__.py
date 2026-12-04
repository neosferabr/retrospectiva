"""Guardrails da Retrospectiva.

Quatro camadas, nesta ordem:

1. **Dados pessoais** saem antes de qualquer análise: telefone, e-mail, CPF,
   CNPJ, CEP, links e @menções viram nada.
2. **Classificação por mensagem**: cada mensagem é comparada com os léxicos
   (palavrões, sexo, insultos/antibullying, política, religião, drogas, álcool,
   violência, brigas, luto/saúde, dinheiro). Se cair em categoria bloqueada ou
   de cuidado, a mensagem inteira sai das análises de texto (palavras, emojis,
   bordões, temas do pico). Ela continua contando só no total de mensagens.
3. **Antiexposição**: nomes de participantes e nomes próprios nunca entram nos
   tops; no modo Vitrine nenhum nome aparece em lugar nenhum; nenhuma métrica
   negativa por pessoa existe no código (não há "quem menos fala", "quem
   some", "quem demora a responder").
4. **Auditoria final**: antes de gravar o HTML, tudo o que vai para a tela é
   varrido de novo. Se qualquer termo bloqueado ou nome proibido aparecer, a
   geração falha. Na dúvida, o sistema bloqueia.

A comparação ignora acentos, maiúsculas, letras repetidas ("porraaaa") e
leetspeak simples ("p0rr4").
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

PASTA = Path(__file__).parent / "lexicos"

SEMPRE = ("palavroes", "sexo", "insultos", "politica", "drogas", "violencia")
LIBERAVEIS = ("religiao", "alcool")
CUIDADO = ("saude_luto", "brigas", "dinheiro")
TODAS = SEMPRE + LIBERAVEIS + CUIDADO

ROTULOS = {
    "palavroes": "palavrões",
    "sexo": "sexo e piadas picantes",
    "insultos": "ofensas e bullying",
    "politica": "política",
    "religiao": "religião",
    "drogas": "drogas e apostas",
    "alcool": "bebida",
    "violencia": "violência",
    "brigas": "brigas e climão",
    "saude_luto": "luto e saúde",
    "dinheiro": "dinheiro e dívidas",
    "dados_pessoais": "dados pessoais",
}

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def canon_token(t: str) -> str:
    t = sem_acento(t.lower())
    if re.search(r"[a-z]", t) and re.search(r"[0-9@$]", t):
        t = t.translate(LEET)
    t = re.sub(r"[^a-z]", "", t)
    return re.sub(r"(.)\1{2,}", r"\1", t)  # porraaaa -> porra


def canon_texto(s: str) -> str:
    return " ".join(x for x in (canon_token(p) for p in re.split(r"[\s\-_/.,;:!?()\[\]{}\"'“”‘’…]+", s)) if x)


@dataclass
class Lexico:
    exatos: dict = field(default_factory=dict)     # token -> categoria
    prefixos: dict = field(default_factory=dict)   # 3 primeiras letras -> [(prefixo, cat)]
    frases: list = field(default_factory=list)     # (frase canônica, cat)
    emojis: dict = field(default_factory=dict)     # emoji -> categoria


@lru_cache(maxsize=1)
def lexico() -> Lexico:
    lx = Lexico()
    for cat in TODAS:
        for ln in (PASTA / f"{cat}.txt").read_text(encoding="utf-8").splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            prefixo = ln.endswith("*")
            termo = canon_texto(ln.rstrip("*"))
            if not termo:
                continue
            if " " in termo:
                lx.frases.append((termo, cat))
            elif prefixo and len(termo) >= 3:
                lx.prefixos.setdefault(termo[:3], []).append((termo, cat))
            else:
                lx.exatos.setdefault(termo, cat)
    for ln in (PASTA / "emojis.txt").read_text(encoding="utf-8").splitlines():
        if ln.strip() and not ln.startswith("#") and "\t" in ln:
            e, cat = ln.split("\t", 1)
            lx.emojis[e.strip().replace("️", "")] = cat.strip()
    return lx


@lru_cache(maxsize=200_000)
def categoria_token(tok: str):
    """Categoria de um token já canônico (ou None)."""
    if not tok:
        return None
    lx = lexico()
    cat = lx.exatos.get(tok)
    if cat:
        return cat
    sem_dobra = re.sub(r"(.)\1+$", r"\1", tok)
    if sem_dobra != tok and sem_dobra in lx.exatos:
        return lx.exatos[sem_dobra]
    for pref, c in lx.prefixos.get(tok[:3], ()):
        if tok.startswith(pref):
            return c
    return None


def categoria_emoji(e: str):
    return lexico().emojis.get(e.replace("️", ""))


def termos_bloqueados(texto: str, alvo: frozenset) -> set:
    """Os termos (canônicos) que fizeram o texto cair em alguma categoria de `alvo`."""
    return {t for t in canon_texto(texto).split() if categoria_token(t) in alvo}


def categorias(texto: str) -> set:
    """Todas as categorias sensíveis presentes num texto."""
    c = canon_texto(texto)
    achadas = {categoria_token(t) for t in c.split()} - {None}
    if c:
        alvo = f" {c} "
        for frase, cat in lexico().frases:
            if f" {frase} " in alvo:
                achadas.add(cat)
    for ch in texto:
        if ord(ch) > 0x2000:
            cat = categoria_emoji(ch)
            if cat:
                achadas.add(cat)
    return achadas


def contem_em_identificador(ident: str) -> str | None:
    """Para @contas do Instagram: procura termos sensíveis dentro do nome junto."""
    c = canon_token(ident)
    cat = categoria_token(c)
    if cat:
        return cat
    lx = lexico()
    for termo, cat in lx.exatos.items():
        if len(termo) >= 5 and termo in c:
            return cat
    for lista in lx.prefixos.values():
        for pref, cat in lista:
            if len(pref) >= 5 and pref in c:
                return cat
    return None


# ---------------------------------------------------------------- dados pessoais
RE_PESSOAIS = re.compile(
    r"(https?://\S+|www\.\S+|"                       # links
    r"[\w.+-]+@[\w-]+\.[\w.]+|"                      # e-mail
    r"@[\w.]+|"                                      # @menção
    r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}|"                 # CPF
    r"\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}|"          # CNPJ
    r"\d{5}-\d{3}|"                                  # CEP
    r"(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4})"  # telefone
)


def limpar_dados_pessoais(texto: str) -> tuple[str, int]:
    novo, n = RE_PESSOAIS.subn(" ", texto)
    return novo, n


# ---------------------------------------------------------------- política
@dataclass
class Politica:
    liberadas: frozenset = frozenset()

    @property
    def bloqueadas(self) -> frozenset:
        return frozenset(SEMPRE) | (frozenset(LIBERAVEIS) - self.liberadas)

    @property
    def fora_dos_tops(self) -> frozenset:
        return self.bloqueadas | frozenset(CUIDADO)

    @staticmethod
    def de(liberar) -> "Politica":
        pedidas = {x.strip().lower() for x in (liberar or []) if x.strip()}
        invalidas = pedidas - set(LIBERAVEIS)
        if invalidas:
            raise ValueError(
                f"Só é possível liberar: {', '.join(LIBERAVEIS)}. "
                f"As categorias {', '.join(sorted(invalidas))} são sempre bloqueadas."
            )
        return Politica(frozenset(pedidas))


@dataclass
class Relatorio:
    """Contagens do que foi filtrado. Nunca guarda o conteúdo filtrado."""
    mensagens_analisadas: int = 0
    mensagens_fora_dos_tops: int = 0
    por_categoria: dict = field(default_factory=dict)
    dados_pessoais_removidos: int = 0
    nomes_protegidos: int = 0
    termos_unicos_bloqueados: set = field(default_factory=set)
    itens_individuais_protegidos: int = 0

    def conta(self, cats):
        for c in cats:
            self.por_categoria[c] = self.por_categoria.get(c, 0) + 1

    def como_dict(self, politica: Politica) -> dict:
        return {
            "mensagens_analisadas": self.mensagens_analisadas,
            "mensagens_fora_dos_tops": self.mensagens_fora_dos_tops,
            # Contagem POR categoria sensível nunca sai daqui: "8 mensagens de política" ou
            # "30 de saúde" já é uma inferência sobre dado sensível do grupo (LGPD, art. 5º, II).
            "dados_pessoais_removidos": self.dados_pessoais_removidos,
            "nomes_protegidos": self.nomes_protegidos,
            "termos_bloqueados_distintos": len(self.termos_unicos_bloqueados),
            "itens_individuais_protegidos": self.itens_individuais_protegidos,
            "categorias_bloqueadas": sorted(ROTULOS[c] for c in politica.bloqueadas),
            "categorias_de_cuidado": sorted(ROTULOS[c] for c in CUIDADO),
            "categorias_liberadas": sorted(ROTULOS[c] for c in politica.liberadas),
        }


# ------------------------------------------------- grupos sobre tema sensível
# Um grupo de apoio a pacientes, de militância ou de recuperação existe POR CAUSA
# de um dado sensível (LGPD, art. 5º, II e art. 11). Postar a retrospectiva dele,
# mesmo sem nomes, já revela algo sobre quem participa. Por isso não geramos.
DOMINANTES = ("politica", "saude_luto", "sexo", "drogas")
LIMITE_DOMINANTE = 0.15


class GrupoSensivel(ValueError):
    pass


def tema_dominante(por_categoria: dict, n_textos: int):
    """A categoria sensível que define o grupo (fração das mensagens de texto), ou None."""
    if n_textos < 30:
        return None
    pior = max(DOMINANTES, key=lambda c: por_categoria.get(c, 0))
    return pior if por_categoria.get(pior, 0) / n_textos >= LIMITE_DOMINANTE else None


def checar_tema_dominante(por_categoria: dict, n_textos: int):
    cat = tema_dominante(por_categoria, n_textos)
    if cat:
        raise GrupoSensivel(
            f"Esta conversa gira em torno de {ROTULOS[cat]} (mais de {int(LIMITE_DOMINANTE * 100)}% das mensagens). "
            "Uma retrospectiva dela revelaria algo sensível sobre quem participa, mesmo sem nomes, "
            "então não vamos gerar. Isso não tem como liberar.")


# ---------------------------------------------------------------- auditoria
class VazamentoBloqueado(RuntimeError):
    pass


def _strings(obj, caminho=""):
    if isinstance(obj, str):
        yield caminho, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in {"guardrails", "_interno"}:
                continue
            yield from _strings(v, f"{caminho}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{caminho}[{i}]")


def auditar(retro: dict, politica: Politica, nomes_proibidos=()) -> None:
    """Última barreira: varre tudo o que vai para a tela."""
    proibidos = {canon_token(n) for n in nomes_proibidos if len(canon_token(n)) >= 3}
    problemas = []
    for caminho, s in _strings(retro):
        cats = categorias(s) & politica.fora_dos_tops
        if cats:
            problemas.append(f"{caminho}: categoria {', '.join(sorted(cats))}")
        if proibidos:
            toks = set(canon_texto(s).split())
            if toks & proibidos:
                problemas.append(f"{caminho}: nome de pessoa no modo Vitrine")
    if problemas:
        raise VazamentoBloqueado(
            "A auditoria final barrou a geração. Nada foi gravado.\n  - " + "\n  - ".join(problemas[:20])
        )
