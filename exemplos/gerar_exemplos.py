"""Gera exportações 100% fictícias para testar e demonstrar a Retrospectiva.

    python exemplos/gerar_exemplos.py

Cria em exemplos/dados/:
  - "Conversa do WhatsApp com Os Brabos.txt"   (galera, formato Android)
  - "Conversa do WhatsApp com Família Souza.txt" (família, formato iPhone)
  - "Conversa do WhatsApp com Time Produto.txt"  (trabalho)
  - "Conversa do WhatsApp com Ana e Bia.txt"     (dupla)
  - "Conversa do WhatsApp com Edifício Jacarandá.txt" (comunidade)
  - instagram-exemplo.zip                          (salvos, curtidas, coleções)
  - contatos-exemplo.vcf                           (agenda)

As conversas trazem, de propósito, palavrões, política, fofoca, um luto e
dados pessoais, para provar que os guardrails seguram tudo.
Nomes, grupos e números são inventados.
"""

import io
import json
import math
import random
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

PASTA = Path(__file__).parent / "dados"
ANO = 2026


def horario(rnd, picos):
    """Sorteia um minuto do dia a partir de picos (hora, peso, largura)."""
    hs = []
    for h in range(24 * 6):
        hh = h / 6
        v = 0.03
        for c, amp, w in picos:
            d = min(abs(hh - c), 24 - abs(hh - c))
            v += amp * math.exp(-(d * d) / (2 * w * w))
        hs.append(v)
    i = rnd.choices(range(144), weights=hs)[0]
    return i * 10 + rnd.randrange(10)


def conversa(rnd, pessoas, frases, picos, por_dia, semana_pico, sensiveis, ios=False, pular_fds=False, luto_semana=None):
    linhas = []
    ini = datetime(ANO, 1, 1)
    for dia in range(365):
        data = ini + timedelta(days=dia)
        if pular_fds and data.weekday() >= 5 and rnd.random() < .8:
            continue
        semana = dia // 7
        n = max(0, int(rnd.gauss(por_dia, por_dia * .5)))
        if semana == semana_pico:
            n = int(n * 4.2) + 20
        if luto_semana is not None and semana == luto_semana:
            n = int(n * 5) + 30
        if rnd.random() < .06:
            n = 0
        minutos = sorted(horario(rnd, picos) for _ in range(n))
        for m in minutos:
            q = data + timedelta(minutes=m, seconds=rnd.randrange(60))
            autor = rnd.choice(pessoas)
            r = rnd.random()
            if luto_semana is not None and semana == luto_semana and r < .5:
                texto = rnd.choice(["meus sentimentos a todos", "descanse em paz, vô", "o velório vai ser amanhã às 10h",
                                    "força pra família nesse luto", "faleceu tranquilo, no hospital"])
            elif r < .06:
                texto = rnd.choice(sensiveis)
            elif r < .17:
                texto = "<Mídia oculta>" if not ios else "‎imagem ocultada"
            elif r < .24:
                texto = "<Mídia oculta>" if not ios else "‎áudio ocultado"
            elif r < .26:
                texto = "Mensagem apagada"
            else:
                texto = rnd.choice(frases)
                if semana == semana_pico and rnd.random() < .4:
                    texto = rnd.choice(frases[-4:])
            if ios:
                linhas.append(f"[{q:%d/%m/%Y}, {q:%H:%M:%S}] {autor}: {texto}")
            else:
                linhas.append(f"{q:%d/%m/%Y} {q:%H:%M} - {autor}: {texto}")
    cab = ("[01/01/2026, 00:00:01] Grupo: ‎As mensagens e as chamadas são protegidas com a criptografia de ponta a ponta."
           if ios else "01/01/2026 00:00 - As mensagens e as chamadas são protegidas com a criptografia de ponta a ponta.")
    return "\n".join([cab] + linhas) + "\n"


SENS_COMUM = [
    "porra, que demora", "pqp esse trânsito", "vsf kkkk", "caralhooo que isso", "esse cara é um idiota",
    "o Lula e o Bolsonaro de novo nesse grupo?", "quem vai votar em quem na eleição", "cala a boca, gordo",
    "me liga no (11) 98765-4321", "meu email é fulano.ficticio@exemplo.com", "olha isso https://exemplo.com/x",
    "fofoca: a ex do Léo tá namorando", "manda nudes kkk", "bora tomar uma cerveja", "amém, Deus abençoe",
]


def main():
    PASTA.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(2026)

    galera = conversa(
        rnd, ["Duda", "Léo", "Rafa", "Gabi", "Thiago", "Nina", "Pedro", "Bia Lima", "Caio"],
        ["kkkkkk", "kkkkkkkkk", "bora?", "bora", "partiu", "quem vai hoje?", "mds 💀", "kkkk eu não acredito",
         "tô chegando", "alguém acordado?", "que horas vai ser?", "😂😂😂", "<Mídia oculta>", "kkkkk mano",
         "isso foi épico", "manda a foto", "vou levar o violão", "partiu bloco", "fantasia pronta 🎭", "bloco amanhã",
         "quem tá com a chave?", "kkkkkk o bloco"],
        [(0.5, 1, 1.6), (22, .72, 1.8), (13, .3, 2)], 34, 7, SENS_COMUM)
    (PASTA / "Conversa do WhatsApp com Os Brabos.txt").write_text(galera, encoding="utf-8")

    familia = conversa(
        rnd, ["Tia Lúcia", "Vó Cida", "Rafa Souza", "Mãe", "Pai", "Júlia", "Tio Beto", "Carol", "Dudu", "Lúcia Souza", "Priscila", "Vini"],
        ["bom dia família ☀️", "bom dia!!", "bom dia 🙏", "boa noite, fiquem com Deus", "já cheguei", "quem leva o quê?",
         "❤️❤️", "que lindo ❤️", "🙏", "foto do almoço", "saudade de vocês", "parabéns, meu amor! 🎂", "feliz aniversário!",
         "domingo tem almoço?", "olha o neto da Carol", "kkk", "churrasco no sábado", "receita do vinagrete",
         "fotos do churrasco", "churrasco foi demais", "vinagrete da vó"],
        [(6.8, .95, 1.1), (12.5, .55, 1.4), (20.5, .75, 1.8)], 50, 28, SENS_COMUM, ios=True, luto_semana=10)
    (PASTA / "Conversa do WhatsApp com Família Souza.txt").write_text(familia, encoding="utf-8")

    trabalho = conversa(
        rnd, [f"Pessoa {i}" for i in range(1, 23)],
        ["bom dia, time", "bora", "fechado", "fechado!", "subiu!", "valeu, time", "alinhado", "reunião às 10h?",
         "deploy feito 🚀", "pode revisar o PR?", "o cliente aprovou", "vou subir a planilha", "documento atualizado",
         "<Mídia oculta>", "lançamento hoje", "parabéns, time 🚀", "subiu! 🚀", "lançamento no ar"],
        [(10, 1, 1.3), (15, .8, 1.8), (18.5, .25, 1)], 40, 37,
        SENS_COMUM[:6] + ["o projeto Falcon da Acme vale R$ 2 milhões", "a Acme pediu desconto", "contrato da Acme assinado"],
        pular_fds=True)
    (PASTA / "Conversa do WhatsApp com Time Produto.txt").write_text(trabalho, encoding="utf-8")

    dupla = conversa(
        rnd, ["Ana", "Bia"],
        ["cafézin?", "cafézin", "tô indo", "tô indo!!", "🫶", "🫶🫶", "bom dia ☀️", "saudade", "me conta tudo",
         "kkkkk", "chegou?", "boa noite 🌙", "amanhã a gente vê", "que dia!", "você não vai acreditar"],
        [(8.2, .7, 1), (13, .45, 1.5), (23.3, 1, 1.2)], 65, 10, SENS_COMUM)
    (PASTA / "Conversa do WhatsApp com Ana e Bia.txt").write_text(dupla, encoding="utf-8")

    vizinhos = [f"Morador {i}" for i in range(1, 187)]
    comunidade = conversa(
        rnd, vizinhos,
        ["bom dia, vizinhos", "obrigado!", "obrigada, vizinha", "alguém viu um gato cinza?", "alguém sabe se a água volta hoje?",
         "chegou encomenda na portaria", "aviso: manutenção do elevador amanhã", "alguém indica eletricista?",
         "bem-vindos ao prédio!", "🙏", "📦 chegou", "🐶 achado no bloco B", "festa junina no salão!",
         "quem traz a fogueira?", "barraca de quentão", "festa junina sábado"],
        [(8, .5, 1.2), (19, 1, 1.5), (12.5, .3, 2)], 42, 24, SENS_COMUM)
    (PASTA / "Conversa do WhatsApp com Edifício Jacarandá.txt").write_text(comunidade, encoding="utf-8")

    # ---------------------------------------------------------------- Instagram
    contas = ["receitasdavovo", "cozinhapratica", "chefemcasa", "viajarbarato", "praiasdobrasil", "memesdodia",
              "treinoemcasa", "decorandoapê", "livrosdasemana", "bolsonaro_oficial_fake", "amiga.qualquer"]
    pesos = [30, 22, 18, 12, 9, 14, 7, 6, 4, 3, 1]
    salvos, curtidos = [], []
    for _ in range(640):
        d = datetime(ANO, 1, 1) + timedelta(days=rnd.randrange(365), minutes=horario(rnd, [(23, 1, 1.4), (12.5, .4, 1.5)]))
        if 9 <= (d.timetuple().tm_yday - 1) // 7 <= 9 and rnd.random() < .5:
            pass
        c = rnd.choices(contas, weights=pesos)[0]
        salvos.append({"title": c, "string_map_data": {"Saved on": {"href": f"https://www.instagram.com/p/{rnd.randrange(10**9)}/", "timestamp": int(d.timestamp())}}})
    for _ in range(1800):
        d = datetime(ANO, 1, 1) + timedelta(days=rnd.randrange(365), minutes=horario(rnd, [(22.5, 1, 1.6), (8, .3, 1)]))
        curtidos.append({"title": rnd.choice(contas), "string_list_data": [{"href": "https://www.instagram.com/p/x/", "value": "👍", "timestamp": int(d.timestamp())}]})
    colecoes = []
    for nome, n in (("Receitas", 48), ("Viagem 2027", 21), ("Treino", 9), ("Casa nova", 14)):
        colecoes.append({"title": "Collection", "string_map_data": {"Name": {"value": nome}, "Creation Time": {"timestamp": int(datetime(ANO, 2, 1).timestamp())}}})
        for _ in range(n):
            colecoes.append({"title": rnd.choice(contas[:4]), "string_map_data": {"Name": {"value": "x"}, "Added Time": {"timestamp": int(datetime(ANO, rnd.randint(1, 12), rnd.randint(1, 28)).timestamp())}}})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("your_instagram_activity/saved/saved_posts.json", json.dumps({"saved_saved_media": salvos}))
        z.writestr("your_instagram_activity/likes/liked_posts.json", json.dumps({"likes_media_likes": curtidos}))
        z.writestr("your_instagram_activity/saved/saved_collections.json", json.dumps({"saved_saved_collections": colecoes}))
    (PASTA / "instagram-exemplo.zip").write_bytes(buf.getvalue())

    # ---------------------------------------------------------------- Contatos
    nomes = ["Ana", "Ana Paula", "Ana Clara", "Ana Lu", "Bruno", "Carla", "Diego", "Eduardo", "Fernanda", "Gustavo",
             "Helena", "Igor", "Juliana", "Karen", "Lucas", "Marina", "Nicolas", "Olívia", "Paulo", "Renata"]
    extras = ["Mãe ❤️", "Pai", "Vó Cida", "Tia Lúcia", "Tio Beto", "Prima Carol", "Sogra", "Cunhado Vini",
              "João Pedreiro", "Marcos Eletricista", "Dra. Paula Dentista", "Jéssica Unhas 💅", "Pizza do Zé 🍕",
              "Uber Carlos", "Gás Ultra", "Seu Jorge Mecânico", "Chaveiro 24h", "Diarista Rose",
              "Rafa Trabalho", "Chefe", "Cliente Acme", "RH Empresa", "Fornecedor Tintas",
              "Galera da Academia 💪", "Léo Futebol ⚽", "Duda Facul", "Turma do Inglês",
              "Não atender", "???", "Golpe", "Fulano gordo", "Thiago Bar 🍺"]
    ddds = ["11"] * 40 + ["21"] * 12 + ["31"] * 8 + ["71"] * 5 + ["81"] * 4 + ["51"] * 3 + ["48"] * 3 + ["61"] * 2
    cards = []
    pool = nomes * 4 + extras
    for i, nome in enumerate(pool):
        tel = f"+55 {rnd.choice(ddds)} 9{rnd.randint(1000, 9999)}-{rnd.randint(1000, 9999)}"
        aniv = f"\nBDAY:19{rnd.randint(60, 99)}-{rnd.choice([3, 3, 3, 5, 7, 8, 10, 12]):02d}-{rnd.randint(1, 28):02d}" if rnd.random() < .45 else ""
        cards.append(f"BEGIN:VCARD\nVERSION:3.0\nFN:{nome}\nTEL;TYPE=CELL:{tel}{aniv}\nEND:VCARD")
    for _ in range(9):
        cards.append(f"BEGIN:VCARD\nVERSION:3.0\nFN:+55 11 9{rnd.randint(1000, 9999)}-{rnd.randint(1000, 9999)}\nTEL:+55119{rnd.randint(10000000, 99999999)}\nEND:VCARD")
    cards.append("BEGIN:VCARD\nVERSION:3.0\nFN:Hostel Lisboa\nTEL:+351 21 000 0000\nEND:VCARD")
    (PASTA / "contatos-exemplo.vcf").write_text("\n".join(cards) + "\n", encoding="utf-8")
    print(f"Exemplos gerados em {PASTA}")


if __name__ == "__main__":
    main()
