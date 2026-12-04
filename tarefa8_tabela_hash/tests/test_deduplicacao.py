import csv
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tarefa8_tabela_hash.deduplicacao import deduplicar_csv
from tarefa8_tabela_hash.dispersao import FUNCOES
from tarefa8_tabela_hash.tabela import METODOS

EXEMPLO = Path(__file__).resolve().parents[1] / "exemplos" / "pessoas.csv"


class TesteDeduplicacao(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.saida = self.pasta / "saida.csv"

    def test_comparacao_no_dataset(self):
        colisoes = {}
        for metodo in METODOS:
            for nome, funcao in FUNCOES.items():
                with self.subTest(metodo=metodo, funcao=nome):
                    resumo = deduplicar_csv(EXEMPLO, funcao=funcao, metodo=metodo)
                    self.assertEqual(
                        (resumo.lidas, resumo.unicas, resumo.duplicatas), (20, 16, 4)
                    )
                    colisoes[metodo, nome] = resumo.colisoes
        self.assertEqual(colisoes["aberto", "universal"], 0)
        self.assertEqual(colisoes["encadeado", "universal"], 0)
        self.assertGreater(
            colisoes["aberto", "divisao"], colisoes["aberto", "multiplicacao"]
        )

    def test_dedup_estavel_com_cpf_formatado_e_colisoes(self):
        for metodo in METODOS:
            with self.subTest(metodo=metodo):
                resumo = deduplicar_csv(
                    EXEMPLO, self.saida, funcao=lambda *_: 0, metodo=metodo
                )
                self.assertEqual(resumo.unicas, 16)
                self.assertGreater(resumo.colisoes, resumo.duplicatas)
                with self.saida.open(encoding="utf-8", newline="") as saida:
                    linhas = list(csv.DictReader(saida))
                self.assertEqual(
                    [linha["cpf"] for linha in linhas],
                    [f"{100000001 + i * 32:011d}" for i in range(16)],
                )
                self.assertEqual(linhas[0]["cidade"], "Rio de Janeiro")
                self.assertEqual(linhas[11]["nome"], "Léo Ramos")

    def test_altera_campo_e_respeita_delimitadores_e_aspas(self):
        entrada = self.pasta / "entrada.csv"
        entrada.write_text(
            'id,nome\n-004,"Rosa, Maria"\n+5,Adão\n-4,Maria\n',
            encoding="utf-8-sig",
        )
        deduplicar_csv(entrada, self.saida, campo="id")
        self.assertEqual(
            self.saida.read_text(encoding="utf-8"),
            'id,nome\n-004,"Rosa, Maria"\n+5,Adão\n',
        )

    def test_cabecalho_sem_linhas_e_chave_invalida(self):
        entrada = self.pasta / "entrada.csv"
        entrada.write_text("cpf,nome\n", encoding="utf-8")
        self.assertEqual(deduplicar_csv(entrada, self.saida).unicas, 0)
        self.assertEqual(self.saida.read_text(encoding="utf-8"), "cpf,nome\n")
        with self.assertRaisesRegex(ValueError, "ausente"):
            deduplicar_csv(entrada, campo="cidade")
        entrada.write_text("cpf,cpf\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "repetidos"):
            deduplicar_csv(entrada)

    def test_campo_com_quebra_de_linha_conserva_o_conteudo(self):
        entrada = self.pasta / "entrada.csv"
        entrada.write_bytes(b'id,nome\r\n1,"uma\rduas"\r\n1,repetida\r\n')
        deduplicar_csv(entrada, self.saida, campo="id")
        with self.saida.open(encoding="utf-8", newline="") as arquivo:
            self.assertEqual(
                list(csv.reader(arquivo)), [["id", "nome"], ["1", "uma\rduas"]]
            )

    def test_saida_existente_preservada_em_entrada_invalida(self):
        entrada = self.pasta / "entrada.csv"
        entrada.write_text(
            "cpf,nome\n00100000001,Ana\ninválido,Maria\n", encoding="utf-8"
        )
        self.saida.write_text("conteúdo anterior", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Linha 3"):
            deduplicar_csv(entrada, self.saida)
        self.assertEqual(self.saida.read_text(encoding="utf-8"), "conteúdo anterior")
        self.assertEqual(set(self.pasta.iterdir()), {entrada, self.saida})
        with self.assertRaisesRegex(ValueError, "diferente"):
            deduplicar_csv(entrada, entrada)

    def test_terminal_funciona_em_subprocesso(self):
        def rodar(*argumentos):
            return subprocess.run(
                [sys.executable, "-m", "tarefa8_tabela_hash", *argumentos],
                capture_output=True,
                encoding="utf-8",
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                timeout=10,
                check=True,
            )

        resumo = rodar(
            "deduplicar", str(EXEMPLO), str(self.saida), "--metodo", "encadeado"
        )
        self.assertIn("Únicas: 16", resumo.stdout)
        relatorio = rodar("comparar", str(EXEMPLO))
        self.assertEqual(len(relatorio.stdout.splitlines()), 15)
        self.assertIn("meio_quadrado", relatorio.stdout)
