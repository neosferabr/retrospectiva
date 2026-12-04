import unittest

from retrospectiva import guardrails as gr


class TestNormalizacao(unittest.TestCase):
    def test_variacoes_de_palavrao(self):
        for t in ["porra", "PORRAAAA", "p0rr4", "Pôrra", "caralhooo", "pqp", "vsf", "krl"]:
            self.assertIn("palavroes", gr.categorias(t), t)

    def test_frases(self):
        self.assertIn("palavroes", gr.categorias("vai tomar no cu"))
        self.assertIn("insultos", gr.categorias("cala a boca, ninguém te perguntou"))
        self.assertIn("saude_luto", gr.categorias("descanse em paz, vô"))

    def test_nao_bloqueia_palavras_comuns(self):
        for t in ["bom dia família", "porque", "por favor", "computador", "Ana chegou", "partiu praia", "cafézin?"]:
            self.assertEqual(gr.categorias(t) & gr.Politica().fora_dos_tops, set(), t)

    def test_emojis(self):
        self.assertIn("sexo", gr.categorias("olha isso 🍆"))
        self.assertIn("alcool", gr.categorias("🍺🍺"))
        self.assertEqual(gr.categorias("❤️🙏😂"), set())


class TestPolitica(unittest.TestCase):
    def test_padrao_bloqueia_tudo(self):
        p = gr.Politica()
        for c in ("palavroes", "sexo", "insultos", "politica", "religiao", "drogas", "alcool", "violencia"):
            self.assertIn(c, p.bloqueadas)
        for c in ("saude_luto", "brigas", "dinheiro"):
            self.assertIn(c, p.fora_dos_tops)

    def test_libera_so_o_permitido(self):
        p = gr.Politica.de(["religiao"])
        self.assertNotIn("religiao", p.bloqueadas)
        with self.assertRaises(ValueError):
            gr.Politica.de(["politica"])
        with self.assertRaises(ValueError):
            gr.Politica.de(["palavroes"])


class TestDadosPessoais(unittest.TestCase):
    def test_remove(self):
        txt = "me liga (11) 98765-4321, email ana@exemplo.com, cpf 123.456.789-09, https://x.com @fulano"
        limpo, n = gr.limpar_dados_pessoais(txt)
        self.assertEqual(n, 5)
        for parte in ("98765", "exemplo.com", "123.456", "x.com", "fulano"):
            self.assertNotIn(parte, limpo)


class TestAuditoria(unittest.TestCase):
    def test_barra_palavrao(self):
        with self.assertRaises(gr.VazamentoBloqueado):
            gr.auditar({"slots": [{"manchete": "a palavra do ano foi porra"}]}, gr.Politica())

    def test_barra_nome_no_vitrine(self):
        with self.assertRaises(gr.VazamentoBloqueado):
            gr.auditar({"slots": [{"nota": "Juliana abre o dia"}]}, gr.Politica(), nomes_proibidos=["Juliana"])

    def test_aceita_texto_limpo(self):
        gr.auditar({"slots": [{"manchete": "“bom dia” foi a frase do ano"}],
                    "guardrails": {"x": "palavrões e política"}}, gr.Politica())

    def test_identificador_instagram(self):
        self.assertEqual(gr.contem_em_identificador("bolsonaro_oficial"), "politica")
        self.assertIsNone(gr.contem_em_identificador("receitasdavovo"))


if __name__ == "__main__":
    unittest.main()
