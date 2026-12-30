"""Verifica as três etapas com dados fictícios, sem rede ou arquivos da pesquisa."""

import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

PASTA = Path(__file__).resolve().parent


class TesteMetadados(unittest.TestCase):
    def test_fluxo(self):
        # O DOI real aciona uma das regras de autoria. Os demais campos são fictícios.
        doi = "10.1016/j.jtrangeo.2019.02.003"
        selecao = (
            f"TY  - JOUR\nTI  - Exemplo A\nDO  - {doi}\nER  - \n\n"
            "TY  - JOUR\nTI  - Exemplo B\nAU  - Souza, Ana\n"
            "AU  - Luz, Rita\nER  - \n\n"
        )
        base = (
            "TY  - Article\nT1  - Exemplo A\nAU  - Nomes concatenados\n"
            f"DO  - https://doi.org/{doi}\nJF  - Revista de exemplo\n"
            "AB  - Resumo de teste\nAB  - Example abstract\n"
            "PY  - 2019\nPY  - 2019\nER  - \n\n"
        )
        anterior = Path.cwd()
        with TemporaryDirectory() as temporaria, patch("urllib.request.urlopen") as rede:
            try:
                os.chdir(temporaria)
                Path("ris_final.ris").write_text(selecao, encoding="utf-8")
                Path("fonte.ris").write_text(base, encoding="utf-8")
                runpy.run_path(str(PASTA / "script_correcao_ris.py"))
                etapa1 = Path("corpus_38_limpo.ris").read_text(encoding="utf-8")
                self.assertIn(f"DO  - {doi}\n", etapa1)
                self.assertIn("JO  - Revista de exemplo\n", etapa1)
                self.assertIn("T2  - Revista de exemplo\n", etapa1)
                self.assertEqual(etapa1.count("AB  - "), 2)
                runpy.run_path(str(PASTA / "script_correcao_AB_ris_final.py"))
                etapa2 = Path("corpus_38_vosviewer.ris").read_text(encoding="utf-8")
                self.assertEqual(etapa2.count("PY  - "), 1)
                self.assertEqual(etapa2.count("AB  - "), 1)
                self.assertIn("AB  - Example abstract\n", etapa2)
                runpy.run_path(str(PASTA / "script_correcao_final.py"))
                etapa3 = Path("corpus_38_final_pronto.ris").read_text(encoding="utf-8")
                self.assertEqual(etapa3.count("TY  - "), 2)
                self.assertIn("AU  - Wang, Kailai\nAU  - Akar, Gulsah\n", etapa3)
                self.assertIn("AU  - Souza, Ana\nAU  - Luz, Rita\n", etapa3)
                self.assertNotIn("Nomes concatenados", etapa3)
                rede.assert_not_called()
            finally:
                os.chdir(anterior)


if __name__ == "__main__":
    unittest.main()
