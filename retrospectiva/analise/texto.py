"""Ferramentas de texto em português: tokens, emojis, risadas, formatação."""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, timedelta

from ..guardrails import canon_token, sem_acento

STOPWORDS = set(sem_acento("""
a à às ao aos o os e é é de da do das dos que q pra pro pros pras para por com sem um uma uns umas no na nos nas em
num numa se eu tu ele ela nós nos vcs vc você vocês voce voces eles elas me te lhe lhes isso isto esse essa esses essas
este esta estes estas aquele aquela aquilo ai aí lá la ja já tá ta to tô tou sim não nao n nem mas mais muito muita
muitos muitas bem só so tb tbm também tambem como quando onde porque pq por quê qual quais quem foi fui ser ter tem
têm tinha tava tava estava está esta estou estão estao vai vou ia era são sao seu sua seus suas meu minha meus minhas
nosso nossa dele dela deles delas né ne neh entao então aqui ali agora hoje ontem amanha amanhã ainda depois antes
tudo todo toda todos todas nada algo ok okay blz oi ola olá ah eh hm hmm hum uhum ahh aham kk vem vou vamos vai
fazer faz fez feito fazendo pode posso podia acho achei sei saber deu dar dá dou vê ver vi viu olha olhe ser sendo
coisa coisas gente pessoal galera dia dias hora horas vez vezes ano anos mês mes semana tipo assim aquela aquele
ate até sobre entre cada outro outra outros outras mesmo mesma msm tão tao então logo bom boa boas bons
ele ela tá tava tô isso aí daí dai pois porém porem the and you for that this with are was have
mensagem mensagens oculta ocultada omitida omitido anexado arquivo imagem video vídeo audio áudio figurinha null
editada apagada https http www com br
""").split())

RE_TOKEN = re.compile(r"[a-zA-ZÀ-ÿ]+(?:[-'][a-zA-ZÀ-ÿ]+)*")
RE_RISADA = re.compile(r"^(k{3,}|(?:ks){2,}k*|(?:ha){2,}h?|(?:he){2,}h?|(?:hi){2,}h?|(?:rs){2,}|(?:hu){2,}|kkk\w*|aushau\w*|ashuash\w*)$", re.I)
RE_EMOJI = re.compile(
    "[\U0001F300-\U0001F5FF\U0001F600-\U0001F64F\U0001F680-\U0001F6FF\U0001F900-\U0001F9FF"
    "\U0001FA70-\U0001FAFF☀-⛿✀-➿⭐⭕❤]"
)
# tons de pele e símbolos de gênero são pedaços de emojis compostos (🙋‍♂️), não emojis próprios
MODIFICADORES = set(chr(c) for c in range(0x1F3FB, 0x1F400)) | {"♀", "♂", "⚧"}

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]
MESES_CURTO = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
DIAS_LONGO = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def tokens(texto: str):
    return RE_TOKEN.findall(texto)


def eh_risada(tok: str) -> bool:
    return bool(RE_RISADA.match(tok))


def emojis(texto: str):
    return [e for e in RE_EMOJI.findall(texto) if e not in MODIFICADORES]


def fmt(n) -> str:
    return f"{int(round(n)):,}".replace(",", ".")


def fmt_duracao(seg: float) -> str:
    seg = max(1, int(round(seg)))
    if seg < 60:
        return f"{seg} segundos"
    m = seg // 60
    if m < 60:
        return "1 minuto" if m == 1 else f"{m} minutos"
    h, m = divmod(m, 60)
    return f"{h} h {m:02d} min" if m else f"{h} h"


def fmt_hora(minutos_do_dia: int) -> str:
    h, m = divmod(int(minutos_do_dia) % 1440, 60)
    return f"{h}h{m:02d}" if m else f"{h}h"


def intervalo_semana(ano: int, idx: int) -> str:
    ini = date(ano, 1, 1) + timedelta(days=idx * 7)
    fim = ini + timedelta(days=6)
    if fim.year != ano:
        fim = date(ano, 12, 31)
    if ini.month == fim.month:
        return f"{ini.day} a {fim.day} de {MESES[ini.month - 1]}"
    return f"{ini.day} de {MESES[ini.month - 1]} a {fim.day} de {MESES[fim.month - 1]}"


def normaliza(lista, piso=0.0):
    mx = max(lista) if lista else 0
    if mx <= 0:
        return [0 for _ in lista]
    return [round(max(piso, v / mx), 3) for v in lista]


def nomes_proprios(textos, minimo=3, limiar=0.7) -> set:
    """Detecta palavras que quase sempre aparecem com inicial maiúscula fora do
    começo de frase: nomes de pessoas, clientes, projetos, lugares. Elas saem
    dos tops para ninguém ser exposto (e nenhum cliente vazar no modo Trabalho)."""
    maiusc, total = Counter(), Counter()
    for t in textos:
        for frase in re.split(r"[.!?\n]+", t):
            toks = tokens(frase)
            for i, tok in enumerate(toks):
                c = canon_token(tok)
                if len(c) < 3:
                    continue
                total[c] += 1
                if i > 0 and tok[0].isupper() and not tok.isupper():
                    maiusc[c] += 1
    return {c for c, n in maiusc.items() if n >= minimo and n / total[c] >= limiar}
