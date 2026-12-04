import csv
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tarefa9_ordenacao.dados import gerar_csv
from tarefa9_ordenacao.ordenacao import ordenar_csv


def gravar(arquivo: Path, linhas, *, delimitador=",", encoding="utf-8") -> None:
    with arquivo.open("w", encoding=encoding, newline="") as entrada:
        csv.writer(entrada, delimiter=delimitador).writerows(linhas)


def ler(arquivo: Path, *, delimitador=",") -> list[list[str]]:
    with arquivo.open(encoding="utf-8", newline="") as entrada:
        return list(csv.reader(entrada, delimiter=delimitador, strict=True))


class TesteOrdenacaoExterna(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.entrada = self.pasta / "entrada.csv"
        self.saida = self.pasta / "saida.csv"

    def assertSemTemporarios(self):
        self.assertEqual(list(self.pasta.glob(".mergesort-*")), [])

    def test_estabilidade_entre_runs_em_ambas_as_ordens(self):
        cabecalho = ["chave", "nome"]
        linhas = [["2", "Ana"], ["1", "Caio"], ["2", "Bia"]]
        gravar(self.entrada, [cabecalho, *linhas])
        for ordem in ("asc", "desc"):
            with self.subTest(ordem=ordem):
                estatisticas = ordenar_csv(
                    self.entrada,
                    self.saida,
                    "chave",
                    tipo="inteiro",
                    ordem=ordem,
                    buffer_bytes=400,
                )
                esperado = sorted(
                    linhas, key=lambda linha: int(linha[0]), reverse=ordem == "desc"
                )
                self.assertEqual(ler(self.saida), [cabecalho, *esperado])
                self.assertEqual(
                    (estatisticas.runs_iniciais, estatisticas.intercalacoes), (3, 2)
                )
                self.assertEqual(estatisticas.maior_run_registros, 1)
                self.assertLessEqual(estatisticas.pico_buffer_estimado_bytes, 400)
        self.assertEqual(ler(self.entrada), [cabecalho, *linhas])
        self.assertSemTemporarios()

    def test_indice_textual_preserva_zeros_a_esquerda(self):
        linhas = [["nome", "codigo"], ["A", "10"], ["B", "0002"], ["C", "2"]]
        gravar(self.entrada, linhas)
        ordenar_csv(self.entrada, self.saida, 1)
        self.assertEqual(ler(self.saida), [linhas[0], linhas[2], linhas[1], linhas[3]])
        ordenar_csv(self.entrada, self.saida, 1, tipo="inteiro")
        self.assertEqual(ler(self.saida), [linhas[0], linhas[2], linhas[3], linhas[1]])

    def test_decimais_comparados_sem_conversao_para_float(self):
        linhas = [
            ["preco", "descricao"],
            ["9007199254740992.2", "maior"],
            ["9007199254740992.1", "menor"],
            ["9007199254740992.10", "empate"],
        ]
        gravar(self.entrada, linhas)
        estatisticas = ordenar_csv(
            self.entrada, self.saida, "preco", tipo="decimal", buffer_bytes=540
        )
        self.assertGreater(estatisticas.runs_iniciais, 1)
        self.assertEqual(ler(self.saida), [linhas[0], linhas[2], linhas[3], linhas[1]])

    def test_virgula_e_quebras_citadas_unicode_bom_e_delimitador(self):
        linhas = [
            ["id", "local"],
            ["3", "João; Serra"],
            ["2", '"Ponto, dois"\rcont.'],
            ["1", "Rio\r\nCentro\nAla"],
        ]
        gravar(self.entrada, linhas, delimitador=";", encoding="utf-8-sig")
        estatisticas = ordenar_csv(
            self.entrada,
            self.saida,
            "id",
            delimitador=";",
            buffer_bytes=450,
        )
        self.assertGreater(estatisticas.runs_iniciais, 1)
        self.assertEqual(ler(self.saida, delimitador=";"), [linhas[0], *linhas[:0:-1]])

    def test_arquivo_com_apenas_cabecalho(self):
        gravar(self.entrada, [["chave", "nome"]])
        estatisticas = ordenar_csv(self.entrada, self.saida, 0)
        self.assertEqual(estatisticas.registros, 0)
        self.assertEqual(estatisticas.runs_iniciais, 0)
        self.assertEqual(estatisticas.intercalacoes, 0)
        self.assertEqual(ler(self.saida), [["chave", "nome"]])
        self.assertSemTemporarios()

    def test_cabecalho_vazio_ou_ambiguo_e_coluna_inexistente(self):
        for linhas, coluna, erro in (
            ([], 0, "cabeçalho"),
            ([["codigo", "codigo"]], "codigo", "ambígua"),
            ([["codigo"]], 1, "inexistente"),
        ):
            with self.subTest(linhas=linhas):
                gravar(self.entrada, linhas)
                with self.assertRaisesRegex(ValueError, erro):
                    ordenar_csv(self.entrada, self.saida, coluna)
                self.assertFalse(self.saida.exists())
        self.assertSemTemporarios()

    def test_linha_invalida_preserva_origem_e_destino(self):
        for ultima, erro in (
            (["1"], "colunas"),
            (["", "sem chave"], "chave vazia"),
            (["NaN", "chave inválida"], "chave inválida"),
        ):
            with self.subTest(ultima=ultima):
                gravar(
                    self.entrada, [["id", "nome"], ["8", "Ana"], ["7", "Bia"], ultima]
                )
                original = self.entrada.read_bytes()
                self.saida.write_bytes(b"resultado existente\r\n")
                with self.assertRaisesRegex(ValueError, erro):
                    ordenar_csv(
                        self.entrada, self.saida, "id", tipo="decimal", buffer_bytes=480
                    )
                self.assertEqual(self.entrada.read_bytes(), original)
                self.assertEqual(self.saida.read_bytes(), b"resultado existente\r\n")
        self.assertSemTemporarios()

    def test_csv_invalido_e_registro_maior_que_buffer(self):
        self.entrada.write_bytes(b'id,nome\n2,"campo sem aspas finais\n')
        with self.assertRaisesRegex(ValueError, "CSV inválido"):
            ordenar_csv(self.entrada, self.saida, 0)
        gravar(self.entrada, [["id", "nome"], ["1", "x" * 1000]])
        with self.assertRaisesRegex(ValueError, "supera o buffer"):
            ordenar_csv(self.entrada, self.saida, 0, buffer_bytes=512)
        self.assertFalse(self.saida.exists())
        self.assertSemTemporarios()

    def test_falha_na_intercalacao_remove_temporarios(self):
        gravar(self.entrada, [["id"], ["2"], ["1"]])
        self.saida.write_bytes(b"anterior\n")
        with patch(
            "tarefa9_ordenacao.ordenacao._intercalar",
            side_effect=OSError("disco cheio"),
        ):
            with self.assertRaisesRegex(OSError, "disco cheio"):
                ordenar_csv(self.entrada, self.saida, 0, buffer_bytes=335)
        self.assertEqual(self.saida.read_bytes(), b"anterior\n")
        self.assertSemTemporarios()

    def test_ordenacao_no_mesmo_caminho(self):
        gravar(self.entrada, [["id"], ["2"], ["1"]])
        ordenar_csv(self.entrada, self.entrada, "id", tipo="inteiro", buffer_bytes=335)
        self.assertEqual(ler(self.entrada), [["id"], ["1"], ["2"]])
        self.assertSemTemporarios()

    def test_conjunto_maior_que_buffer_compara_com_referencia(self):
        rng = random.Random(9)
        cabecalho = ["codigo", "linhagem", "descricao"]
        linhas = [
            [str(rng.randrange(50)), str(i), "descrição" * rng.randrange(1, 12)]
            for i in range(1800)
        ]
        gravar(self.entrada, [cabecalho, *linhas])
        estatisticas = ordenar_csv(
            self.entrada, self.saida, "codigo", tipo="inteiro", buffer_bytes=8192
        )
        self.assertGreater(self.entrada.stat().st_size, 8192)
        self.assertGreater(estatisticas.runs_iniciais, 10)
        self.assertEqual(estatisticas.intercalacoes, estatisticas.runs_iniciais - 1)
        self.assertEqual(estatisticas.registros, len(linhas))
        self.assertEqual(
            ler(self.saida),
            [cabecalho, *sorted(linhas, key=lambda linha: int(linha[0]))],
        )
        self.assertSemTemporarios()

    def test_gerador_e_cli(self):
        gerar_csv(self.entrada, 53)
        _, *linhas = ler(self.entrada)
        ids = [int(linha[0]) for linha in linhas]
        self.assertEqual(sorted(ids), list(range(1, 54)))
        self.assertNotEqual(ids, sorted(ids))
        with self.assertRaises(FileExistsError):
            gerar_csv(self.entrada, 53)
        resultado = subprocess.run(
            [
                sys.executable,
                "-m",
                "tarefa9_ordenacao",
                "ordenar",
                str(self.entrada),
                str(self.saida),
                "--indice",
                "0",
                "--tipo",
                "inteiro",
                "--ordem",
                "desc",
                "--buffer-bytes",
                "1024",
            ],
            capture_output=True,
            encoding="utf-8",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=10,
            check=True,
        )
        self.assertIn("Registros: 53", resultado.stdout)
        self.assertEqual(
            [int(linha[0]) for linha in ler(self.saida)[1:]], list(range(53, 0, -1))
        )
        self.assertSemTemporarios()
