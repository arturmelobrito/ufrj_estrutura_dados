import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tarefa6_arvore_binaria_busca.__main__ import _argumentos
from tarefa6_arvore_binaria_busca.arquivo import ArquivoIndexado
from tarefa6_arvore_binaria_busca.registros import CAMPOS, TAMANHO_LINHA, Registro


def pessoa(numero: int, nome: str = "Ana", data: str = "2000-01-01") -> Registro:
    return Registro.de_campos(f"{numero:011d}", nome, data)


class TesteArquivo(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.dados = self.pasta / "pessoas.txt"
        self.base = ArquivoIndexado(self.dados)

    def test_layout_fixo_utf8_e_validacao(self):
        registro = pessoa(3, '  Joá, "Júnior"  ')
        linha = registro.serializar()
        self.assertEqual(len(linha), TAMANHO_LINHA)
        self.assertEqual(Registro.ler_linha(linha), registro)
        self.assertIsNone(Registro.ler_linha(b"0" + linha[1:]))
        for cpf, nome, data in (
            ("123", "Ana", "2000-01-01"),
            ("00000000000", "é" * 61, "2000-01-01"),
            ("00000000000", "A|B", "2000-01-01"),
            ("00000000000", "A\nB", "2000-01-01"),
            ("00000000000", "Ana", "2000-02-30"),
            ("00000000000", "Ana", "20000101"),
        ):
            with self.subTest(cpf=cpf, nome=nome, data=data):
                with self.assertRaises(ValueError):
                    Registro.de_campos(cpf, nome, data)

    def test_anexo_fora_de_ordem_remocao_sem_renumerar_e_reinsercao(self):
        a, b, c = pessoa(42), pessoa(5), pessoa(35)
        with self.base as base:
            self.assertEqual([base.inserir(r) for r in (a, b, c)], [1, 2, 3])
            self.assertEqual(
                self.dados.read_bytes(),
                a.serializar() + b.serializar() + c.serializar(),
            )
            with self.assertRaises(ValueError):
                base.inserir(b)
            self.assertEqual(base.remover(b.cpf), b)
            self.assertEqual(list(base.buscar("cpf", b.cpf)), [])
            self.assertEqual(list(base.buscar("cpf", c.cpf)), [(3, c)])
            marcado = b"0" + b.serializar()[1:]
            self.assertEqual(
                self.dados.read_bytes(), a.serializar() + marcado + c.serializar()
            )
            self.assertEqual(base.inserir(b), 4)
            self.assertEqual(list(base.buscar("cpf", b.cpf)), [(4, b)])
            with self.assertRaises(KeyError):
                base.remover(pessoa(22).cpf)

    def test_indices_multiplos_repeticoes_e_reabertura_sem_reler_dados(self):
        a = pessoa(9, "Lúcia")
        b = pessoa(3, "LÚCIA")
        c = pessoa(5, "Caio", "2001-01-01")
        with self.base as base:
            base.inserir(a)
            base.criar_indice("nome")
            base.inserir(b)
            base.criar_indice("nascimento")
            base.inserir(c)
            self.assertEqual(list(base.buscar("nome", "LÚCIA")), [(1, a), (2, b)])
        with patch.object(Registro, "ler_linha", wraps=Registro.ler_linha) as leituras:
            with ArquivoIndexado(self.dados) as base:
                self.assertEqual(base.campos_indexados, CAMPOS)
                self.assertEqual(list(base.buscar("cpf", pessoa(20).cpf)), [])
                self.assertEqual(list(base.buscar("nascimento", "1999-01-01")), [])
                leituras.assert_not_called()
                self.assertEqual(
                    list(base.buscar("nascimento", "2000-01-01")), [(1, a), (2, b)]
                )
                self.assertEqual(leituras.call_count, 2)
                base.remover(a.cpf)
                self.assertEqual(list(base.buscar("nome", "lúcia")), [(2, b)])
        with self.base as base:
            self.assertEqual(list(base.buscar("nascimento", "2000-01-01")), [(2, b)])

    def test_importa_csv_e_exporta_os_tres_criterios(self):
        csv_origem = self.pasta / "origem.csv"
        linhas = [
            list(CAMPOS),
            [pessoa(10).cpf, "Zélia", "2000-01-01"],
            [pessoa(2).cpf, 'Bia, "B"', "2001-01-01"],
            [pessoa(6).cpf, 'Bia, "B"', "2000-01-01"],
        ]
        with csv_origem.open("w", encoding="utf-8-sig", newline="") as arq:
            csv.writer(arq).writerows(linhas)
        with self.base as base:
            self.assertEqual(base.importar_csv(csv_origem), 3)
            with self.assertRaises(ValueError):
                list(base.buscar("nome", "Bia"))
            for campo in CAMPOS:
                base.criar_indice(campo)
            for campo, esperado in (
                ("cpf", [2, 6, 10]),
                ("nome", [2, 6, 10]),
                ("nascimento", [10, 6, 2]),
            ):
                destino = self.pasta / f"{campo}.csv"
                self.assertEqual(base.exportar_csv(campo, destino), 3)
                with destino.open(encoding="utf-8", newline="") as arq:
                    registros = list(csv.DictReader(arq))
                self.assertEqual([int(r["cpf"]) for r in registros], esperado)
            with self.assertRaises(FileExistsError):
                base.exportar_csv("cpf", self.dados)

    def test_importacao_invalida_preserva_o_prefixo(self):
        entrada = self.pasta / "entrada.csv"
        entrada.write_text(
            "cpf,nome,nascimento\n00000000001,Ana,2000-01-01\ncpf,Beto,2024-01-01\n",
            encoding="utf-8",
        )
        with self.base as base:
            with self.assertRaisesRegex(ValueError, "Linha 3"):
                base.importar_csv(entrada)
            self.assertEqual(list(base.buscar("cpf", pessoa(1).cpf)), [(1, pessoa(1))])

    def test_reconstroi_indice_truncado_e_mantem_os_campos(self):
        with self.base as base:
            base.inserir(pessoa(3))
            base.criar_indice("nome")
        with self.base.caminho_indice.open("a", encoding="utf-8") as diario:
            diario.write('["inserir"')
        with self.base as base:
            self.assertEqual(base.campos_indexados, ("cpf", "nome"))
            self.assertEqual(list(base.buscar("nome", "Ana")), [(1, pessoa(3))])

    def test_recupera_anexo_parcial_e_reutiliza_a_posicao(self):
        with self.base as base:
            base.inserir(pessoa(1))
        info = self.dados.stat()
        pendente = ["pendente", "inserir", 2, [info.st_dev, info.st_ino, info.st_size]]
        with self.base.caminho_indice.open("a", encoding="utf-8") as diario:
            diario.write(json.dumps(pendente) + "\n")
        with self.dados.open("ab") as dados:
            dados.write(pessoa(2).serializar()[:9])
        with self.base as base:
            self.assertEqual(self.dados.read_bytes(), pessoa(1).serializar())
            self.assertEqual(list(base.buscar("cpf", pessoa(2).cpf)), [])
            self.assertEqual(base.inserir(pessoa(2)), 2)

    def test_interrupcao_apos_gravar_dados_reconstroi_os_indices(self):
        with self.base as base:
            base.criar_indice("nascimento")
            with patch.object(
                base, "_aplicar_indices", side_effect=OSError("falha no índice")
            ):
                with self.assertRaises(OSError):
                    base.inserir(pessoa(1))
            with self.assertRaisesRegex(RuntimeError, "Reabra"):
                list(base.buscar("cpf", pessoa(1).cpf))
        with self.base as base:
            self.assertEqual(
                list(base.buscar("nascimento", "2000-01-01")), [(1, pessoa(1))]
            )

    def test_linha_incompleta_sem_diario_fica_intacta(self):
        bruto = pessoa(1).serializar() + b"abc"
        self.dados.write_bytes(bruto)
        with self.assertRaisesRegex(ValueError, "linha incompleta"):
            with self.base:
                self.fail("A base está incompleta.")
        self.assertEqual(self.dados.read_bytes(), bruto)

    def test_sessao_exclusiva_e_compactacao(self):
        with self.base as base:
            with self.assertRaises(OSError):
                with ArquivoIndexado(self.dados):
                    self.fail("A sessão concorrente deveria ficar bloqueada.")
            base.inserir(pessoa(1))
            base.inserir(pessoa(2))
            base.remover(pessoa(1).cpf)
            diario = base.caminho_indice
            antes = diario.stat().st_size
            base.reindexar()
            self.assertLess(diario.stat().st_size, antes)
        with self.base as base:
            self.assertEqual(list(base.buscar("cpf", pessoa(2).cpf)), [(2, pessoa(2))])

    def test_terminal_e_caminho_windows(self):
        with patch("sys.platform", "win32"):
            self.assertEqual(
                _argumentos(r'"C:\Minha base\pessoas.csv"'),
                [r"C:\Minha base\pessoas.csv"],
            )
        resultado = subprocess.run(
            [sys.executable, "-m", "tarefa6_arvore_binaria_busca", str(self.dados)],
            input=(
                "inserir 00000000001 2000-01-01 João Costa\nindexar nome\n"
                "buscar nome JOÃO COSTA\nremover 00000000001\n"
                "buscar nome JOÃO COSTA\nsair\n"
            ),
            capture_output=True,
            encoding="utf-8",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=10,
            check=True,
        )
        self.assertIn(
            "Linha 1 | 00000000001 | João Costa | 2000-01-01", resultado.stdout
        )
        self.assertIn("Nenhum registro encontrado.", resultado.stdout)
