import random
import unittest

from tarefa6_arvore_binaria_busca.arvore import ArvoreBinariaBusca


class TesteArvore(unittest.TestCase):
    def test_vazia_e_limpeza(self):
        arvore = ArvoreBinariaBusca()
        self.assertIsNone(arvore.raiz)
        self.assertEqual((len(arvore), arvore.altura), (0, 0))
        for percurso in (
            arvore.pre_ordem,
            arvore.em_ordem,
            arvore.pos_ordem,
            arvore.em_largura,
        ):
            self.assertEqual(list(percurso()), [])
        for operacao in (arvore.buscar, arvore.remover):
            with self.assertRaises(KeyError):
                operacao(3)
        arvore.limpar()
        arvore.inserir(1, "a")
        arvore.inserir(2, "b")
        raiz = arvore.raiz
        arvore.limpar()
        self.assertEqual(len(arvore), 0)
        self.assertIsNone(arvore.raiz)
        self.assertIsNone(raiz.direita)
        arvore.inserir(5, "reuso")
        self.assertEqual(arvore.buscar(5), "reuso")

    def test_iterador_e_todos_os_percursos(self):
        arvore = ArvoreBinariaBusca((i, str(i)) for i in [8, 4, 12, 2, 6, 14, 5])
        for percurso, esperado in (
            (arvore.pre_ordem(), [8, 4, 2, 6, 5, 12, 14]),
            (arvore.em_ordem(), [2, 4, 5, 6, 8, 12, 14]),
            (arvore.pos_ordem(), [2, 5, 6, 4, 14, 12, 8]),
            (arvore.em_largura(), [8, 4, 12, 2, 6, 14, 5]),
            (arvore.em_profundidade(), [8, 4, 2, 6, 5, 12, 14]),
            (arvore.em_profundidade("simetrica"), [2, 4, 5, 6, 8, 12, 14]),
            (arvore.em_profundidade("pos"), [2, 5, 6, 4, 14, 12, 8]),
        ):
            self.assertEqual(list(percurso), [(i, str(i)) for i in esperado])
        with self.assertRaises(ValueError):
            arvore.em_profundidade("largura")
        with self.assertRaises(KeyError):
            arvore.inserir(8, "duplicado")
        self.assertEqual(arvore.buscar(8), "8")

    def test_remove_folha_no_com_um_filho_e_raiz_com_dois(self):
        arvore = ArvoreBinariaBusca((i, str(i)) for i in [8, 4, 12, 2, 6, 10, 11, 14])
        self.assertEqual(arvore.remover(2), "2")
        self.assertEqual(arvore.remover(4), "4")
        self.assertEqual(arvore.remover(8), "8")
        self.assertEqual(arvore.raiz.chave, 10)
        self.assertEqual([i for i, _ in arvore.em_ordem()], [6, 10, 11, 12, 14])
        self.assertEqual(len(arvore), 5)

    def test_intervalo_inclusivo_e_chaves_compostas(self):
        arvore = ArvoreBinariaBusca(
            ((nome, linha), linha)
            for nome, linha in [("Ana", 8), ("Ana", 2), ("Caio", 5), ("Ana", 10)]
        )
        self.assertEqual(
            list(arvore.intervalo(("Ana", 2), ("Ana", 10))),
            [(("Ana", i), i) for i in [2, 8, 10]],
        )
        self.assertEqual(list(arvore.intervalo(("B", 0), ("B", 15))), [])

    def test_operacoes_iterativas_na_abb_degenerada(self):
        arvore = ArvoreBinariaBusca((i, i) for i in range(1200))
        self.assertEqual(arvore.altura, 1200)
        self.assertEqual(arvore.buscar(1199), 1199)
        self.assertEqual(next(arvore.pos_ordem()), (1199, 1199))
        self.assertEqual(arvore.remover(1199), 1199)
        arvore.limpar()
        self.assertEqual(arvore.altura, 0)

    def test_avl_em_insercoes_ordenadas_e_mutacoes_mistas(self):
        arvore = ArvoreBinariaBusca(((i, -i) for i in range(500)), balancear=True)
        self.assertLessEqual(arvore.altura, 13)
        esperado = dict(arvore.em_ordem())
        rng = random.Random(6)

        def verificar(no, minimo, maximo):
            if no is None:
                return 0
            self.assertLess(minimo, no.chave)
            self.assertLess(no.chave, maximo)
            esquerda = verificar(no.esquerda, minimo, no.chave)
            direita = verificar(no.direita, no.chave, maximo)
            self.assertLessEqual(abs(esquerda - direita), 1)
            self.assertEqual(no.altura, 1 + max(esquerda, direita))
            return no.altura

        for _ in range(300):
            i = rng.randrange(800)
            if i in esperado:
                self.assertEqual(arvore.remover(i), esperado.pop(i))
            else:
                esperado[i] = -i
                arvore.inserir(i, -i)
            verificar(arvore.raiz, -1, 800)
        self.assertEqual(list(arvore.em_ordem()), sorted(esperado.items()))
        self.assertEqual(len(arvore), len(esperado))
