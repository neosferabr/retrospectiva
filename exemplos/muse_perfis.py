"""Perfis 100% fictícios de resumo do Muse, para testar se o pipeline se adapta a cada contexto.

    python3 exemplos/muse_perfis.py exemplos/dados/muse

Cada perfil descreve: tamanho, grupos de hashtags (com peso), chance de post sem hashtag,
formatos, horários e meses. Nada aqui vem de dados de pessoas reais.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

RUIDO = ["fyp", "reels", "viral", "explore"]

PERFIS = {
    "moda": dict(n=180, grupos=[(5, ["moda", "outfit", "streetwear", "lookdodia", "tenis"]), (3, ["brecho", "thrift", "vintage"]), (2, ["acessorios", "joias"])],
                 sem_tag=0.1, formato={"reel": .8, "carrossel": .15, "post": .05}, horas=range(9, 23), meses=range(1, 13)),
    "comida": dict(n=220, grupos=[(5, ["receita", "airfryer", "receitafacil", "jantar"]), (4, ["confeitaria", "bolo", "doces", "brigadeiro"]), (2, ["churrasco", "carnes"]), (2, ["restaurante", "gastronomia", "cafe"])],
                   sem_tag=0.08, formato={"reel": .85, "carrossel": .1, "post": .05}, horas=range(6, 22), meses=range(1, 13)),
    "memes": dict(n=300, grupos=[(1, ["meme", "humor"]), (1, ["relatable"])], sem_tag=0.88, formato={"reel": .93, "post": .07},
                  horas=[23, 0, 1, 2, 3, 22, 23, 0, 1], meses=range(1, 13)),
    "futebol_es": dict(n=150, grupos=[(5, ["futbol", "laliga", "golazo", "realmadrid"]), (3, ["messi", "champions", "seleccion"]), (2, ["entrenamiento", "gimnasio"])],
                       sem_tag=0.1, formato={"reel": .75, "carrossel": .1, "post": .15}, horas=range(10, 24), meses=range(1, 13)),
    "japones": dict(n=120, grupos=[(4, ["旅行", "東京", "京都", "日本"]), (3, ["ラーメン", "グルメ", "寿司"]), (2, ["アニメ", "漫画"])],
                    sem_tag=0.1, formato={"reel": .6, "carrossel": .2, "post": .2}, horas=range(8, 23), meses=range(1, 13)),
    "pequeno": dict(n=25, grupos=[(3, ["plantas", "jardim", "horta"]), (1, ["decoracao"])], sem_tag=0.1, formato={"reel": .6, "post": .4},
                    horas=range(8, 20), meses=range(3, 9)),
    "ecletico": dict(n=2000, grupos=[(1, g) for g in (
        ["viagem", "mochilao", "roteiro"], ["receita", "doces", "jantar"], ["treino", "academia", "corrida"], ["filme", "cinema", "serie"],
        ["jogos", "gamer", "playstation"], ["moda", "outfit", "brecho"], ["musica", "playlist", "show"], ["decoracao", "reforma", "plantas"],
        ["fotografia", "camera", "edicao"], ["carros", "motos", "automotivo"], ["pets", "cachorro", "gatos"], ["livros", "leitura", "poesia"])],
                 sem_tag=0.05, formato={"reel": .6, "carrossel": .25, "post": .15}, horas=range(7, 24), meses=range(1, 13)),
    "concurseiro": dict(n=140, grupos=[(5, ["concursopublico", "estudos", "mapasmentais", "questoes"]), (3, ["direitoconstitucional", "portugues", "raciocinio"]), (1, ["rotinadeestudos"])],
                        sem_tag=0.1, formato={"carrossel": .55, "reel": .35, "post": .1}, horas=range(5, 23), meses=[1, 2, 3, 4, 9, 10, 11]),
    "reservado": dict(n=120, grupos=[(6, ["politica", "eleicoes", "oracao", "biblia"]), (1, ["receita", "doces"])],
                      sem_tag=0.1, formato={"reel": .7, "post": .3}, horas=range(8, 23), meses=range(1, 13)),
    # hashtags de cauda longa, como em contas reais: cada post usa uma variação diferente da mesma raiz
    "cauda_longa": dict(n=300, grupos=[(5, ["{p}design"]), (4, ["{p}fashion", "{p}style"]), (3, ["{p}travel"])],
                        variantes=["graphic", "ui", "web", "brand", "motion", "product", "street", "solo", "city", "luxury"],
                        sem_tag=0.35, formato={"reel": .85, "carrossel": .1, "post": .05}, horas=range(6, 23), meses=range(1, 13)),
}


def _escolhe(rng, pesos):
    return rng.choices(list(pesos), weights=list(pesos.values()))[0]


def gerar(nome: str, semente: int = 7) -> list:
    p = PERFIS[nome]
    rng = random.Random(f"{nome}-{semente}")
    pesos_g = [g[0] for g in p["grupos"]]
    meses = list(p["meses"])
    posts = []
    for i in range(p["n"]):
        tags = []
        if rng.random() > p["sem_tag"]:
            _, pool = rng.choices(p["grupos"], weights=pesos_g)[0]
            if "variantes" in p:
                tags = [t.format(p=rng.choice(p["variantes"])) for t in rng.sample(pool, k=min(len(pool), 1))]
                tags += [pool[0].format(p=rng.choice(p["variantes"]))] if rng.random() < .6 else []
                if rng.random() < .25:  # parte dos posts também usa a raiz sozinha (#design, #fashion, #travel)
                    raiz = next(r for r in ("design", "fashion", "style", "travel") if tags[0].endswith(r))
                    tags.append(raiz)
            else:
                tags = rng.sample(pool, k=min(len(pool), rng.randint(1, 3)))
            if rng.random() < .3:
                tags.append(rng.choice(RUIDO))
        formato = _escolhe(rng, p["formato"])
        m = rng.choice(meses)
        d = rng.randint(1, 28)
        h = rng.choice(list(p["horas"]))
        posts.append({
            "media_id": f"{nome}-{i}",
            "post_creation_time": f"2026-{m:02d}-{d:02d} {h:02d}:{rng.randint(0, 59):02d}:00",
            "post_type": "reel" if formato == "reel" else "post",
            "media_type": "VIDEO" if formato == "reel" else "IMAGE",
            "is_carousel": formato == "carrossel",
            "like_count": int(rng.lognormvariate(6, 2)),
            "comment_count": rng.randint(0, 50),
            "hashtags": tags,
            "creator_id": rng.randint(1, max(8, p["n"] // 2)),
        })
    return posts


def main(saida="exemplos/dados/muse"):
    pasta = Path(saida)
    pasta.mkdir(parents=True, exist_ok=True)
    for nome in PERFIS:
        (pasta / f"{nome}.json").write_text(json.dumps(gerar(nome), ensure_ascii=False), encoding="utf-8")
    print(f"{len(PERFIS)} perfis em {pasta}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
