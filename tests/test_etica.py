"""Controles de ética e privacidade (LGPD): cada promessa tem um teste."""

import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from retrospectiva import guardrails as gr
from retrospectiva.analise import whatsapp as an
from retrospectiva.parsers.whatsapp import Mensagem
from retrospectiva.render import html

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "exemplos" / "dados"


def setUpModule():
    from tests.test_ponta_a_ponta import setUpModule as gerar
    gerar()


def conversa(linhas_por_autor, dias=60):
    """Gera mensagens fictícias: {autor: [textos]} repetidos ao longo de `dias` dias."""
    msgs, t0 = [], datetime(2026, 3, 1, 9)
    i = 0
    for d in range(dias):
        for autor, textos in linhas_por_autor.items():
            for tx in textos:
                msgs.append(Mensagem(t0 + timedelta(days=d, minutes=i % 600), autor, tx))
                i += 7
    return sorted(msgs, key=lambda m: m.quando)


def cli(*args):
    return subprocess.run([sys.executable, "-m", "retrospectiva", *args], capture_output=True, text=True, cwd=RAIZ)


class TestAnonimatoMinimo(unittest.TestCase):
    def test_palavra_de_uma_pessoa_so_nao_vira_destaque(self):
        msgs = conversa({
            "Ana": ["churrasco no sábado", "xablau total", "praia amanhã"],  # "xablau" é cacoete só da Ana
            "Bia": ["churrasco confirmado", "levo carvão", "praia amanhã cedo"],
            "Caio": ["churrasco top", "levo carvão também", "praia amanhã sim"],
            "Duda": ["churrasco sim", "carvão comprado", "praia amanhã"],
        })
        r = an.analisar(msgs, mood="galera")
        voz = next(s for s in r["slots"] if s["id"] == "voz")
        palavras = [p for p, _ in voz["palavras"]]
        self.assertIn("churrasco", palavras)
        self.assertNotIn("xablau", palavras)
        self.assertNotIn("xablau", json.dumps(r, ensure_ascii=False))
        self.assertGreater(r["guardrails"]["itens_individuais_protegidos"], 0)


class TestSemInferenciaSensivel(unittest.TestCase):
    def test_sem_contagem_por_categoria_no_que_sai(self):
        r = an.analisar(__import__("retrospectiva.parsers.whatsapp", fromlist=["ler"]).ler(
            DADOS / "Conversa do WhatsApp com Família Souza.txt"))
        self.assertNotIn("por_categoria", r["guardrails"])
        h = html(r)
        self.assertNotIn("por_categoria", h)
        self.assertNotIn('"luto e saúde":', h)

    def test_grupo_sobre_tema_sensivel_nao_gera(self):
        msgs = conversa({a: ["a eleição e o candidato do partido", "bom dia"] for a in ("Ana", "Bia", "Caio")})
        with self.assertRaises(gr.GrupoSensivel):
            an.analisar(msgs, mood="galera")
        with self.assertRaises(ValueError):  # não é liberável
            gr.Politica.de(["politica"])


class TestControlesDaLinhaDeComando(unittest.TestCase):
    def test_modo_grupo_exige_combinado(self):
        arq = str(DADOS / "Conversa do WhatsApp com Os Brabos.txt")
        with tempfile.TemporaryDirectory() as d:
            sem = cli("whatsapp", arq, "--modo", "grupo", "--saida", d)
            self.assertEqual(sem.returncode, 5)
            self.assertFalse(list(Path(d).glob("*.html")))
            com = cli("whatsapp", arq, "--modo", "grupo", "--combinei-com-o-grupo", "--saida", d, "--json")
            self.assertEqual(com.returncode, 0, com.stderr)
            self.assertTrue(json.loads(com.stdout)["avisos"])

    def test_instagram_oculta_contas_por_padrao(self):
        with tempfile.TemporaryDirectory() as d:
            out = cli("instagram", str(DADOS / "instagram-exemplo.zip"), "--saida", d, "--json")
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertNotIn('"@', Path(json.loads(out.stdout)["json"]).read_text(encoding="utf-8"))

    def test_diagnostico_json_sem_categorias(self):
        out = cli("diagnostico", str(DADOS / "Conversa do WhatsApp com Família Souza.txt"), "--json")
        self.assertNotIn("por_categoria_pct", json.loads(out.stdout)["temas_sensiveis"])

    def test_limpar_apaga_so_retrospectivas(self):
        with tempfile.TemporaryDirectory() as d:
            cli("contatos", str(DADOS / "contatos-exemplo.vcf"), "--saida", d)
            (Path(d) / "meu-arquivo.html").write_text("<p>não é retrospectiva</p>")
            self.assertEqual(cli("limpar", "--saida", d).returncode, 0)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["meu-arquivo.html"])


if __name__ == "__main__":
    unittest.main()
