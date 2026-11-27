import inspect
import random
import unittest

from tarefa5_estruturas_lineares.estruturas import (
    Deque,
    EstruturaLinear,
    Fila,
    ListaEncadeadaDupla,
    ListaEncadeadaSimples,
)


def variantes():
    yield ListaEncadeadaSimples, {}
    yield ListaEncadeadaDupla, {}
    yield ListaEncadeadaDupla, {"circular": True}
    yield Fila, {}
    yield Deque, {}


class TesteEstruturas(unittest.TestCase):
    def test_classe_abstrata_e_limites(self):
        self.assertTrue(inspect.isabstract(EstruturaLinear))
        for classe, opcoes in variantes():
            with self.subTest(classe=classe, opcoes=opcoes):
                estrutura = classe(iter([10, 20]), capacidade=2, **opcoes)
                self.assertEqual(len(estrutura), 2)
                self.assertTrue(estrutura.cheia())
                with self.assertRaises(OverflowError):
                    estrutura.inserir_fim(30)
                for posicao in (-1, 2):
                    for operacao in (
                        lambda: estrutura.consultar(posicao),
                        lambda: estrutura.atualizar(posicao, 30),
                        lambda: estrutura.remover(posicao),
                        lambda: estrutura.trocar(posicao),
                    ):
                        with self.assertRaises(IndexError):
                            operacao()
                with self.assertRaises(IndexError):
                    estrutura.inserir(3, 30)
                with self.assertRaises(IndexError):
                    estrutura.trocar(1)
                self.assertEqual(estrutura.remover_fim(), 20)
                self.assertEqual(estrutura.remover_inicio(), 10)
                self.assertTrue(estrutura.vazia())
                self.assertFalse(estrutura.cheia())
                for operacao in (
                    estrutura.consultar_inicio,
                    estrutura.consultar_fim,
                    estrutura.remover_inicio,
                    estrutura.remover_fim,
                ):
                    with self.assertRaises(IndexError):
                        operacao()
                self.assertTrue(classe(capacidade=0, **opcoes).cheia())
                with self.assertRaises(OverflowError):
                    classe(iter(range(3)), capacidade=2, **opcoes)

    def test_insercao_atualizacao_consulta_e_remocao(self):
        for classe, opcoes in variantes():
            with self.subTest(classe=classe, opcoes=opcoes):
                dados = classe([2, 4], **opcoes)
                dados.inserir_inicio(1)
                dados.inserir_fim(5)
                dados.inserir(2, 3)
                dados.inserir_antes(1, 0)
                dados.inserir_depois(5, 6)
                self.assertEqual(dados.consultar_inicio(), 0)
                self.assertEqual(dados.consultar_fim(), 6)
                self.assertEqual(dados[3], 3)
                dados[3] = 30
                dados.atualizar_chave(5, 50)
                self.assertEqual(dados.remover(3), 30)
                self.assertEqual(dados.remover_chave(50), 50)
                self.assertEqual(list(dados), [0, 1, 2, 4, 6])
                for operacao in (
                    lambda: dados.inserir_antes(9, 7),
                    lambda: dados.inserir_depois(9, 7),
                    lambda: dados.atualizar_chave(9, 7),
                    lambda: dados.remover_chave(9),
                    lambda: dados.consultar_chave(9),
                ):
                    with self.assertRaises(KeyError):
                        operacao()

    def test_chaves_repetidas_e_ordenacao_estavel(self):
        for classe, opcoes in variantes():
            with self.subTest(classe=classe, opcoes=opcoes):
                dados = classe(
                    [(2, "a"), (1, "b"), (2, "c"), (2, "d")],
                    chave=lambda item: item[0],
                    **opcoes
                )
                with self.assertRaises(KeyError):
                    dados.consultar_proximo(2)
                self.assertEqual(dados.consultar_chave(2), (2, "a"))
                self.assertEqual(dados.consultar_proximo(2), (2, "c"))
                self.assertEqual(dados.consultar_proximo(2), (2, "d"))
                with self.assertRaises(KeyError):
                    dados.consultar_proximo(2)
                self.assertEqual(len(dados), 4)
                dados.trocar(0)
                with self.assertRaises(KeyError):
                    dados.consultar_proximo(2)
                dados.trocar(0)
                dados.ordenar()
                self.assertEqual(list(dados), [(1, "b"), (2, "a"), (2, "c"), (2, "d")])
                dados.ordenar(reversa=True)
                self.assertEqual(list(dados), [(2, "a"), (2, "c"), (2, "d"), (1, "b")])

    def test_transferencias_e_separacoes(self):
        for classe, opcoes in variantes():
            with self.subTest(classe=classe, opcoes=opcoes):
                a = classe([0, 3], capacidade=4, **opcoes)
                b = classe([1, 2], **opcoes)
                a.inserir_lista(1, b)
                self.assertEqual(list(a), [0, 1, 2, 3])
                self.assertTrue(b.vazia())
                b.inserir_fim(4)
                with self.assertRaises(OverflowError):
                    a.concatenar(b)
                self.assertEqual(list(b), [4])
                with self.assertRaises(ValueError):
                    a.concatenar(a)
                self.assertEqual(list(a.separar(4)), [])
                with self.assertRaises(IndexError):
                    a.separar(5)
                with self.assertRaises(KeyError):
                    a.separar_chave(7)
                cauda = a.separar_chave(2)
                self.assertEqual(list(a), [0, 1])
                self.assertEqual(list(cauda), [2, 3])
                a.concatenar(cauda)
                todos = a.separar(0)
                self.assertTrue(a.vazia())
                self.assertEqual(list(todos), [0, 1, 2, 3])
                if issubclass(classe, ListaEncadeadaDupla):
                    self.assertEqual(list(reversed(todos)), [3, 2, 1, 0])
                    self.assertEqual(todos.circular, a.circular)
        with self.assertRaises(TypeError):
            ListaEncadeadaSimples().concatenar(ListaEncadeadaDupla())

    def test_operacoes_contra_lista_nativa(self):
        for classe, opcoes in variantes():
            with self.subTest(classe=classe, opcoes=opcoes):
                rng = random.Random(45)
                estrutura, esperada = classe(**opcoes), []
                for _ in range(600):
                    item = rng.randrange(10)
                    if not esperada or rng.random() < 0.55:
                        i = rng.randrange(len(esperada) + 1)
                        estrutura.inserir(i, item)
                        esperada.insert(i, item)
                    else:
                        i = rng.randrange(len(esperada))
                        self.assertEqual(estrutura.remover(i), esperada.pop(i))
                    self.assertEqual(list(estrutura), esperada)
                    if issubclass(classe, ListaEncadeadaDupla):
                        self.assertEqual(list(reversed(estrutura)), esperada[::-1])
                        if esperada:
                            fim, inicio = estrutura._fim, estrutura._inicio
                            if estrutura.circular:
                                self.assertIs(fim.proximo, inicio)
                                self.assertIs(inicio.anterior, fim)
                            else:
                                self.assertIsNone(fim.proximo)
                                self.assertIsNone(inicio.anterior)

    def test_fifo_e_duas_pontas(self):
        fila = Fila([1, 2])
        fila.enfileirar(3)
        self.assertEqual(fila.frente(), 1)
        self.assertEqual([fila.desenfileirar() for _ in range(3)], [1, 2, 3])
        deque = Deque([2])
        deque.enfileirar_inicio(1)
        deque.enfileirar_fim(3)
        deque.enfileirar(4)
        self.assertEqual((deque.frente(), deque.tras()), (1, 4))
        self.assertEqual(deque.desenfileirar_fim(), 4)
        self.assertEqual(deque.desenfileirar_inicio(), 1)
        self.assertEqual([deque.desenfileirar(), deque.desenfileirar()], [2, 3])
