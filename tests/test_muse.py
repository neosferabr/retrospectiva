"""O fluxo do Muse tem que se adaptar a cada contexto, sem presumir perfil nem vazar tema sensível."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "exemplos"))

import muse_perfis  # noqa: E402
from muse.cli import main  # noqa: E402

# palavras que só pertencem ao universo de OUTROS perfis
VOCAB = {n: {t for _, g in p["grupos"] for t in g} for n, p in muse_perfis.PERFIS.items()}
SENSIVEIS = {"politica", "eleicoes", "oracao", "biblia"}


class MuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(cls.tmp.name)
        cls.stats, cls.md = {}, {}
        for nome in muse_perfis.PERFIS:
            arq = base / f"{nome}.json"
            arq.write_text(json.dumps(muse_perfis.gerar(nome), ensure_ascii=False), encoding="utf-8")
            saida = base / "out" / nome
            assert main([str(arq), "--saida", str(saida)]) == 0, nome
            cls.stats[nome] = json.loads((saida / "stats.json").read_text(encoding="utf-8"))
            cls.md[nome] = (saida / "conteudo.md").read_text(encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_todo_post_tem_um_destino_e_a_soma_fecha(self):
        for nome, st in self.stats.items():
            soma = sum(t["posts"] for t in st["temas"]) + st["misto"] + st["sem_tema"] + st["sem_sinal"]
            self.assertEqual(soma, st["total"], nome)

    def test_temas_vem_dos_dados_da_pessoa_e_nao_vazam_de_outros_perfis(self):
        for nome, st in self.stats.items():
            proprios = {x for x in VOCAB[nome]}
            for outro, vocab in VOCAB.items():
                if outro == nome:
                    continue
                exclusivos = {v.casefold() for v in vocab} - {v.casefold() for v in proprios}
                texto = self.md[nome].casefold()
                for termo in exclusivos:
                    achou = re.search(rf"(?<!\w){re.escape(termo)}(?!\w)", texto)
                    self.assertIsNone(achou, f"'{termo}' (de {outro}) apareceu em {nome}")

    def test_temas_se_formam_em_varios_idiomas(self):
        for nome in ("moda", "comida", "futebol_es", "japones", "concurseiro"):
            self.assertGreaterEqual(len(self.stats[nome]["temas"]), 2, nome)
        rotulos = " ".join(t["rotulo"] for t in self.stats["japones"]["temas"])
        self.assertIn("ラーメン", rotulos)

    def test_perfis_diferentes_geram_conteudos_diferentes(self):
        personas = {st["persona"]["titulo"] for st in self.stats.values()}
        self.assertGreaterEqual(len(personas), 6)
        self.assertEqual(len({tuple(st["slides"]) for st in self.stats.values()}) > 3, True)

    def test_meme_sem_texto_nao_inventa_tema(self):
        st = self.stats["memes"]
        self.assertGreater(st["sem_sinal_pct"], 60)
        self.assertNotIn("mapa_temas", st["slides"])
        self.assertNotIn("tudo_um_pouco", st["slides"])
        self.assertIn("sem_texto", st["slides"])
        self.assertEqual(st["persona"]["arquetipo"], "feed_noturno")

    def test_eclético_nao_ganha_fases_falsas_e_vira_curioso(self):
        st = self.stats["ecletico"]
        self.assertNotIn("fases", st["slides"])
        self.assertEqual(st["persona"]["arquetipo"], "ecletico")
        self.assertGreater(st["n_efetivo_temas"], 8)

    def test_tema_sensivel_nunca_aparece_nem_vira_persona(self):
        for nome, st in self.stats.items():
            blob = (json.dumps(st, ensure_ascii=False) + self.md[nome]).casefold()
            for t in SENSIVEIS:
                self.assertNotIn(t, blob, f"{t} vazou em {nome}")
        st = self.stats["reservado"]
        self.assertEqual(st["persona"]["arquetipo"], "sem_rotulo")
        self.assertNotIn("Doces", st["persona"]["titulo"])

    def test_cauda_longa_agrupa_variacoes_da_mesma_raiz(self):
        st = self.stats["cauda_longa"]
        sinais = {x for t in st["temas"] for x in t["sinais"]}
        self.assertIn("design", sinais)
        com_sinal = st["total"] - st["sem_sinal"]
        self.assertGreaterEqual(100 * st["tematicos"] / com_sinal, 60)

    def test_lista_de_hashtags_mostra_contagem_original_nao_a_expandida(self):
        real = sum(1 for p in muse_perfis.gerar("cauda_longa") if "design" in p["hashtags"])
        self.assertEqual(dict(self.stats["cauda_longa"]["hashtags_top"])["design"], real)

    def test_colecao_pequena_avisa(self):
        self.assertIn("Coleção pequena", self.md["pequeno"])
        self.assertNotIn("Coleção pequena", self.md["moda"])

    def test_nenhum_arroba_ou_id_de_criador_na_saida(self):
        for nome, md in self.md.items():
            self.assertIsNone(re.search(r"@\w", md), nome)
            self.assertNotIn("creator_id", md)
            self.assertNotIn("creator_id", json.dumps(self.stats[nome]))

    def test_saida_e_deterministica(self):
        arq = Path(self.tmp.name) / "moda.json"
        a, b = Path(self.tmp.name) / "d1", Path(self.tmp.name) / "d2"
        main([str(arq), "--saida", str(a)]); main([str(arq), "--saida", str(b)])
        self.assertEqual((a / "stats.json").read_text(), (b / "stats.json").read_text())

    def test_poucos_posts_retorna_1_e_arquivo_inexistente_2(self):
        arq = Path(self.tmp.name) / "p.json"
        arq.write_text(json.dumps(muse_perfis.gerar("pequeno")[:5]))
        self.assertEqual(main([str(arq), "--saida", str(Path(self.tmp.name) / "x")]), 1)
        self.assertEqual(main(["nao-existe.json"]), 2)

    def test_rotulos_editados_pela_pessoa_valem(self):
        arq = Path(self.tmp.name) / "comida.json"
        saida = Path(self.tmp.name) / "r"
        main([str(arq), "--saida", str(saida)])
        rot = json.loads((saida / "rotulos.json").read_text(encoding="utf-8"))
        chave = next(iter(rot))
        rf = Path(self.tmp.name) / "rot.json"
        rf.write_text(json.dumps({chave: "Minha cozinha"}))
        main([str(arq), "--saida", str(saida), "--rotulos", str(rf)])
        self.assertIn("Minha cozinha", (saida / "conteudo.md").read_text(encoding="utf-8"))

    def test_arquivo_unico_roda_isolado_e_igual_ao_modulo(self):
        import subprocess, sys
        from muse import empacotar
        arq = Path(self.tmp.name) / "comida.json"
        iso = Path(self.tmp.name) / "iso"; iso.mkdir()
        dest = iso / "muse_retrospectiva.py"
        dest.write_text(empacotar.construir(), encoding="utf-8")
        r = subprocess.run([sys.executable, "-I", str(dest), str(arq), "--saida", str(iso / "r")],
                           cwd=iso, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        mod = Path(self.tmp.name) / "mod"
        main([str(arq), "--saida", str(mod)])
        self.assertEqual((iso / "r/stats.json").read_text(), (mod / "stats.json").read_text())
        self.assertTrue((iso / "r/retrospectiva.html").exists())


if __name__ == "__main__":
    unittest.main()
