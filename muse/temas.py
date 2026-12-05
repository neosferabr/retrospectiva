"""Descoberta de temas a partir dos dados da própria pessoa (sem taxonomia fixa).

Algoritmo (determinístico, só contagem):
1. Cada post vira um conjunto de sinais (hashtags e termos) já normalizados.
2. Saem os sinais sensíveis, os de ruído de plataforma e os genéricos (presentes em
   mais de `max_df` dos posts).
3. Sinais com apoio mínimo viram candidatos. Do mais frequente para o menos, cada
   candidato livre vira semente de um tema; entram nele os sinais cuja maioria dos
   posts também tem a semente (afinidade >= `afinidade_membro`).
4. O post recebe o tema que mais bate com os sinais dele. Empate = "misto".
   Sem sinal nenhum = "sem_sinal". Com sinal, mas fora dos temas = "sem_tema".
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from . import sinais as S


def _piso(pct, absoluto, n):
    return max(absoluto, math.ceil(n * pct / 100))


def conjuntos(posts, cfg) -> list:
    """Lista de conjuntos de chaves de sinal por post, já filtrados."""
    ruido = {S.chave(x) for x in cfg["ruido"]}
    bruto = [{S.chave(s) for s in p.sinais if S.chave(s)} for p in posts]
    n = len(posts)
    df = Counter(k for c in bruto for k in c)
    genericos = {k for k, v in df.items() if n >= 20 and v / n > cfg["max_df"]}
    limpos = [{k for k in c if k not in ruido and k not in genericos and not S.sensivel(k)} for c in bruto]
    return _expandir(limpos, cfg, n), limpos


def _tamanho_minimo(stem: str, cfg) -> int:
    """Escritas densas (japonês, chinês, coreano) carregam mais por caractere."""
    denso = all(ord(ch) >= 0x2E80 for ch in stem)
    return cfg["stem_min_len_denso"] if denso else cfg["stem_min_len"]


def _expandir(conj, cfg, n):
    """Uma hashtag frequente vale também para as hashtags que a contêm.

    Posts reais usam variações ("uidesign", "webdesign", "branddesign"): sem isso, cada variação
    fica rara demais para formar tema. Só entram como "raiz" hashtags com apoio mínimo.
    """
    apoio = Counter(k for c in conj for k in c)
    minimo = _piso(cfg["min_support_pct"], cfg["min_support_abs"], n)
    raizes = [k for k, v in apoio.items() if v >= minimo and len(k) >= _tamanho_minimo(k, cfg)]
    saida = []
    for c in conj:
        extra = {r for r in raizes for k in c if r != k and r in k}
        saida.append(c | extra)
    return saida


def descobrir(posts, cfg, rotulos=None) -> dict:
    n = len(posts)
    conj, limpos = conjuntos(posts, cfg)
    apoio = Counter(k for c in conj for k in c)
    minimo = _piso(cfg["min_support_pct"], cfg["min_support_abs"], n)
    cand = sorted((k for k, v in apoio.items() if v >= minimo), key=lambda k: (-apoio[k], k))
    candset = set(cand)
    co = defaultdict(Counter)
    for c in conj:
        c = c & candset
        for a in c:
            for b in c:
                if a != b:
                    co[a][b] += 1
    livre, temas = set(cand[:300]), []
    for semente in cand[:300]:
        if semente not in livre:
            continue
        membros = [semente]
        livre.discard(semente)
        while True:
            # entra quem tem ligação forte com a semente OU boa afinidade média com o tema todo.
            # A ligação com a semente deixa o tema crescer sem diluir; a média evita pontes entre assuntos.
            melhor, nota_melhor = None, 0.0
            for c in sorted(livre, key=lambda k: (-apoio[k], k)):
                media = sum(co[c][m] for m in membros) / (apoio[c] * len(membros))
                da_semente = co[c][semente] / apoio[c]
                nota = max(da_semente / cfg["afinidade_semente"], media / cfg["afinidade_membro"])
                if nota > nota_melhor:
                    melhor, nota_melhor = c, nota
            if melhor is None or nota_melhor < 1.0:
                break
            membros.append(melhor)
            livre.discard(melhor)
        temas.append({"semente": semente, "sinais": sorted(membros, key=lambda k: (-apoio[k], k))})

    temas = _fundir(temas, conj, cfg)
    sinal_tema = {s: i for i, t in enumerate(temas) for s in t["sinais"]}
    atrib = []  # índice do tema, "misto", "sem_tema" ou "sem_sinal"
    for c in conj:
        if not c:
            atrib.append("sem_sinal")
            continue
        pts = Counter(sinal_tema[s] for s in c if s in sinal_tema)
        if not pts:
            atrib.append("sem_tema")
            continue
        top = pts.most_common()
        atrib.append("misto" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0])

    cont = Counter(a for a in atrib if isinstance(a, int))
    piso_tema = _piso(cfg["min_posts_tema_pct"], cfg["min_posts_tema_abs"], n)
    ordem = [i for i, v in cont.most_common() if v >= piso_tema][: cfg["max_temas"]]
    renum = {i: j for j, i in enumerate(ordem)}
    saida = []
    for i in ordem:
        t = temas[i]
        rot = (rotulos or {}).get(t["semente"]) or _rotulo(t["sinais"])
        saida.append({"rotulo": rot, "semente": t["semente"], "sinais": t["sinais"][:6], "posts": cont[i]})
    atrib2 = [renum[a] if isinstance(a, int) and a in renum else ("sem_tema" if isinstance(a, int) else a) for a in atrib]
    return {"temas": saida, "atribuicao": atrib2, "conjuntos": conj, "originais": limpos}


def _rotulo(sinais):
    """Os dois sinais mais frequentes que não são variação um do outro."""
    a = sinais[0]
    b = next((x for x in sinais[1:] if x not in a and a not in x), None)
    return S.rotulo(a) + (" · " + S.rotulo(b) if b else "")


def _fundir(temas, conj, cfg):
    """Une temas quando a maioria dos posts do menor também pertence ao maior (ex.: IA, Claude, ChatGPT)."""
    limite = cfg["fundir_sobreposicao"]
    grupos = [{"semente": t["semente"], "sinais": list(t["sinais"]),
               "posts": {i for i, c in enumerate(conj) if c & set(t["sinais"])}} for t in temas]
    mudou = True
    while mudou:
        mudou = False
        grupos.sort(key=lambda g: (-len(g["posts"]), g["semente"]))
        for j in range(len(grupos) - 1, 0, -1):
            menor = grupos[j]
            for i in range(j):
                maior = grupos[i]
                if menor["posts"] and len(menor["posts"] & maior["posts"]) / len(menor["posts"]) >= limite:
                    maior["sinais"] += [x for x in menor["sinais"] if x not in maior["sinais"]]
                    maior["posts"] |= menor["posts"]
                    del grupos[j]
                    mudou = True
                    break
            if mudou:
                break
    return [{"semente": g["semente"], "sinais": g["sinais"]} for g in grupos]
