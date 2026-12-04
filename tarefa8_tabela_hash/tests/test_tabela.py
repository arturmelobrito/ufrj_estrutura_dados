import random
import unittest

from tarefa8_tabela_hash.dispersao import FUNCOES, divisao, universal
from tarefa8_tabela_hash.tabela import METODOS, TabelaHash


class TesteTabela(unittest.TestCase):
    def test_colisoes_nao_confundem_dados_e_duplicatas(self):
        for metodo in METODOS:
            with self.subTest(metodo=metodo):
                tabela = TabelaHash(capacidade=8, funcao=lambda *_: 0, metodo=metodo)
                self.assertTrue(tabela.inserir(10, "Ana"))
                self.assertTrue(tabela.inserir(20, "Bia"))
                self.assertFalse(tabela.inserir(10, "Ana atualizada"))
                self.assertEqual(tabela.buscar(10), "Ana")
                self.assertFalse(tabela.inserir(10, "Ana atualizada", substituir=True))
                self.assertEqual(
                    dict(tabela.itens()), {10: "Ana atualizada", 20: "Bia"}
                )
                self.assertGreater(tabela.colisoes, 0)
                for acao in (tabela.buscar, tabela.remover):
                    with self.assertRaises(KeyError):
                        acao(30)

    def test_remocao_no_inicio_nao_interrompe_sondagem(self):
        tabela = TabelaHash(capacidade=8, funcao=lambda _, m: m - 1)
        tabela.inserir(10, "primeiro")
        tabela.inserir(20, "segundo")
        self.assertEqual(tabela.remover(10), "primeiro")
        self.assertEqual(tabela.buscar(20), "segundo")
        self.assertFalse(tabela.inserir(20, "duplicata após posição removida"))
        self.assertTrue(tabela.inserir(30, "novo"))
        self.assertEqual(dict(tabela.itens()), {20: "segundo", 30: "novo"})

    def test_encadeamento_remove_inicio_meio_e_fim(self):
        tabela = TabelaHash(capacidade=16, funcao=lambda *_: 0, metodo="encadeado")
        for i in range(5):
            tabela.inserir(i, i)
        for chave in (4, 2, 0):
            self.assertEqual(tabela.remover(chave), chave)
        self.assertEqual(dict(tabela.itens()), {1: 1, 3: 3})

    def test_reorganiza_quadros_com_remocoes(self):
        tabela = TabelaHash(capacidade=8, funcao=divisao)
        for i in range(6):
            tabela.inserir(i, i)
        for i in range(5):
            tabela.remover(i)
        tabela.inserir(6, 6)
        self.assertEqual(tabela.redimensionamentos, 0)
        tabela.inserir(7, 7)
        self.assertEqual(tabela.capacidade, 8)
        self.assertEqual(tabela.redimensionamentos, 1)
        self.assertEqual(dict(tabela.itens()), {5: 5, 6: 6, 7: 7})

    def test_crescimento_preserva_chaves_para_as_sete_funcoes(self):
        for metodo in METODOS:
            for nome, funcao in FUNCOES.items():
                with self.subTest(metodo=metodo, funcao=nome):
                    tabela = TabelaHash(2, funcao=funcao, metodo=metodo)
                    for chave in range(-21, 21):
                        tabela.inserir(chave, str(chave))
                    self.assertGreater(tabela.capacidade, 2)
                    self.assertEqual(len(tabela), 42)
                    for chave in range(-21, 21):
                        self.assertEqual(tabela.remover(chave), str(chave))
                    self.assertEqual(list(tabela.itens()), [])

    def test_operacoes_aleatorias_preservam_o_mapa(self):
        rng = random.Random(15)
        operacoes = [(rng.randrange(3), rng.randrange(-50, 50)) for _ in range(800)]
        for metodo in METODOS:
            with self.subTest(metodo=metodo):
                tabela = TabelaHash(4, metodo=metodo)
                esperado = {}
                for i, (operacao, chave) in enumerate(operacoes):
                    if operacao == 0:
                        self.assertEqual(
                            tabela.inserir(chave, i), chave not in esperado
                        )
                        esperado.setdefault(chave, i)
                    elif chave in esperado:
                        if operacao == 1:
                            self.assertEqual(tabela.remover(chave), esperado.pop(chave))
                        else:
                            self.assertEqual(tabela.buscar(chave), esperado[chave])
                    else:
                        acao = tabela.remover if operacao == 1 else tabela.buscar
                        with self.assertRaises(KeyError):
                            acao(chave)
                self.assertEqual(dict(tabela.itens()), esperado)

    def test_funcoes_cobrem_os_intervalos_e_sao_reproduziveis(self):
        for nome, funcao in FUNCOES.items():
            with self.subTest(funcao=nome):
                for chave in (-10100000001, -1, 0, 1, 10100000001):
                    for capacidade in (2, 3, 32, 97):
                        indice = funcao(chave, capacidade)
                        self.assertGreaterEqual(indice, 0)
                        self.assertLess(indice, capacidade)
        funcoes = [universal(42), universal(42)]
        self.assertEqual(
            [funcoes[0](i, 89) for i in range(20)],
            [funcoes[1](i, 89) for i in range(20)],
        )

    def test_configuracao_e_valor_none(self):
        for valor in (0, 1, 2.5, True):
            with self.assertRaises(ValueError):
                TabelaHash(valor)
        with self.assertRaises(ValueError):
            TabelaHash(metodo="indefinido")
        with self.assertRaises(TypeError):
            TabelaHash(funcao=None)
        tabela = TabelaHash(funcao=lambda *_: -43)
        with self.assertRaises(TypeError):
            tabela.inserir("12", "invalido")
        self.assertTrue(tabela.inserir(12, None))
        self.assertIsNone(tabela.buscar(12))
        self.assertIsNone(tabela.remover(12))
