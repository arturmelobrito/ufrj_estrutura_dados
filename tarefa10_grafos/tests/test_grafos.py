from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest
from xml.etree.ElementTree import parse

from tarefa10_grafos.algoritmos import bfs, caminho_largura, dfs, dijkstra
from tarefa10_grafos.benchmark import medir
from tarefa10_grafos.diagramas import salvar_svg
from tarefa10_grafos.exemplos import automato, mer, rede, ruas, validar_numero
from tarefa10_grafos.grafos import (
    Digrafo,
    Grafo,
    Hipergrafo,
    Multigrafo,
    REPRESENTACOES,
)

SVG = {"svg": "http://www.w3.org/2000/svg"}


class TesteGrafos(unittest.TestCase):
    def test_mesmos_percursos_em_quatro_representacoes(self):
        for criar, origem, esperada_bfs, esperada_dfs in (
            (
                rede,
                "Ana",
                ["Ana", "Bruno", "Lia", "Caio", "Dora"],
                ["Ana", "Bruno", "Caio", "Lia", "Dora"],
            ),
            (ruas, "A", ["A", "B", "C", "D", "E"], ["A", "B", "D", "E", "C"]),
            (
                automato,
                "q0",
                ["q0", "q1", "q2", "q3", "q4", "q6", "q5", "q7", "q8"],
                ["q0", "q1", "q2", "q4", "q5", "q6", "q7", "q8", "q3"],
            ),
            (
                mer,
                "Pessoa",
                ["Pessoa", "Projeto", "Papel", "Instituição"],
                ["Pessoa", "Projeto", "Papel", "Instituição"],
            ),
        ):
            for armazenamento in REPRESENTACOES:
                with self.subTest(caso=criar.__name__, armazenamento=armazenamento):
                    grafo = criar(armazenamento)
                    self.assertEqual(bfs(grafo, origem), esperada_bfs)
                    self.assertEqual(dfs(grafo, origem), esperada_dfs)

    def test_none_como_chave_esta_disponivel_em_buscas(self):
        for armazenamento in REPRESENTACOES:
            grafo = Grafo(armazenamento)
            for chave in ("a", None, "b"):
                grafo.adicionar_vertice(chave)
            grafo.adicionar_aresta("a", None)
            grafo.adicionar_aresta(None, "b")
            self.assertEqual(bfs(grafo, None), [None, "a", "b"])
            self.assertEqual(bfs(grafo, "a"), ["a", None, "b"])
            self.assertEqual(caminho_largura(grafo, "a", None), ["a", None])

    def test_simetria_restricoes_e_registro(self):
        for armazenamento in REPRESENTACOES:
            for classe in (Grafo, Digrafo):
                grafo = classe(armazenamento)
                registro = {"nome": "Ana"}
                grafo.adicionar_vertice("A", registro)
                grafo.adicionar_vertice("B")
                self.assertIs(grafo.vertice("A").registro, registro)
                aresta = grafo.adicionar_aresta("A", "B")
                self.assertEqual(list(grafo.saidas("A")), [aresta])
                self.assertEqual(
                    list(grafo.saidas("B")), [] if grafo.dirigido else [aresta]
                )
                with self.assertRaises(ValueError):
                    grafo.adicionar_aresta("A", "A")
                with self.assertRaises(ValueError):
                    grafo.adicionar_aresta("A", "B")
                with self.assertRaises(KeyError):
                    grafo.adicionar_aresta("A", "C")
                with self.assertRaises(ValueError):
                    grafo.adicionar_vertice("A")
                grafo.adicionar_vertice("C")
                self.assertEqual(list(grafo.saidas("C")), [])
                self.assertEqual(list(grafo.arestas), [aresta])
                if grafo.dirigido:
                    grafo.adicionar_aresta("B", "A")
                else:
                    with self.assertRaises(ValueError):
                        grafo.adicionar_aresta("B", "A")

    def test_lacos_paralelas_e_direcao_do_multigrafo(self):
        for armazenamento in REPRESENTACOES:
            for dirigido in (False, True):
                grafo = Multigrafo(armazenamento, dirigido=dirigido)
                grafo.adicionar_vertice(1)
                grafo.adicionar_vertice(2)
                a = grafo.adicionar_aresta(1, 2, rotulo="a")
                b = grafo.adicionar_aresta(1, 2, rotulo="b")
                laco = grafo.adicionar_aresta(1, 1, rotulo="c")
                self.assertEqual(list(grafo.vizinhos(1)), [(2, a), (2, b), (1, laco)])
                self.assertEqual(list(grafo.saidas(2)), [] if dirigido else [a, b])
                self.assertEqual(bfs(grafo, 1), [1, 2])

    def test_hiperarestas_compartilham_pares_sem_perder_identidade(self):
        for armazenamento in REPRESENTACOES:
            grafo = Hipergrafo(armazenamento)
            for vertice in "ABCDX":
                grafo.adicionar_vertice(vertice)
            ternaria = grafo.adicionar_aresta(*"ABC", rotulo="3")
            quaternaria = grafo.adicionar_aresta(*"ABCD", rotulo="4")
            unitario = grafo.adicionar_aresta("D")
            self.assertEqual(list(grafo.saidas("A")), [ternaria, quaternaria])
            self.assertEqual(list(grafo.saidas("D")), [quaternaria, unitario])
            self.assertEqual(bfs(grafo, "A"), list("ABCD"))
            for membros in ("", "AAB", "CBA"):
                with self.assertRaises(ValueError):
                    grafo.adicionar_aresta(*membros)

    def test_caminhos_na_rede_e_nas_ruas(self):
        for armazenamento in REPRESENTACOES:
            social = rede(armazenamento)
            mapa = ruas(armazenamento)
            self.assertEqual(
                caminho_largura(social, "Ana", "Dora"), ["Ana", "Bruno", "Caio", "Dora"]
            )
            self.assertIsNone(caminho_largura(social, "Ana", "Eva"))
            self.assertEqual(dijkstra(mapa, "A", "E"), (800, list("ACBDE")))
            self.assertIsNone(dijkstra(mapa, "E", "A"))
            self.assertEqual(dijkstra(mapa, "E", "E"), (0, ["E"]))

    def test_dijkstra_valida_pesos_e_aceita_chaves_heterogeneas(self):
        grafo = Digrafo()
        for chave in ("a", 2, ("c",), "d"):
            grafo.adicionar_vertice(chave)
        grafo.adicionar_aresta("a", 2, peso=0)
        grafo.adicionar_aresta("a", ("c",), peso=0)
        grafo.adicionar_aresta(("c",), "d", peso=1)
        self.assertEqual(dijkstra(grafo, "a", "d"), (1, ["a", ("c",), "d"]))
        for valor in (float("nan"), float("inf"), -float("inf")):
            with self.assertRaises(ValueError):
                grafo.adicionar_aresta("a", "d", peso=valor)
        grafo.adicionar_aresta("a", "d", peso=-1)
        with self.assertRaises(ValueError):
            dijkstra(grafo, "a", "d")

    def test_automato_com_os_nove_estados_e_expoente_obrigatorio(self):
        aceitos = ("1e0", "+1.2e-3", "-.5E+2", "5.E3", "00e00", "123456e789")
        rejeitados = (
            "",
            ".",
            "12",
            "1.5",
            "e2",
            "1e",
            "1e+",
            "1.e-+2",
            "1e2.3",
            "1,5e2",
            " 1e2",
            "1e2 ",
            "١e2",
            "1e2e3",
        )
        for armazenamento in REPRESENTACOES:
            grafo = automato(armazenamento)
            finais = [v.chave for v in grafo.vertices if v.registro.final]
            self.assertEqual(finais, ["q8"])
            for text in aceitos + rejeitados:
                with self.subTest(armazenamento=armazenamento, texto=text):
                    self.assertEqual(validar_numero(text, grafo), text in aceitos)

    def test_svg_mapa_e_mer(self):
        with TemporaryDirectory() as caminho:
            saida = Path(caminho)
            mapa = salvar_svg(ruas(), saida / "mapa.svg", titulo="Mapa")
            er = salvar_svg(
                mer(), saida / "mer.svg", titulo="MER", entidade_relacao=True
            )
            xml_mapa, xml_er = parse(mapa), parse(er)
            arestas = xml_mapa.findall("svg:line", SVG)
            self.assertEqual(len(arestas), 6)
            self.assertTrue(all(a.get("marker-end") for a in arestas))
            self.assertEqual(len(xml_er.findall("svg:line", SVG)), 7)
            self.assertEqual(len(xml_er.findall("svg:polygon", SVG)), 2)
            rotulos = [elemento.text for elemento in xml_er.findall("svg:text", SVG)]
            self.assertIn("Alocação (3)", rotulos)
            self.assertIn("Convênio (4)", rotulos)

    def test_benchmark_compara_os_quatro_tipos_e_representacoes(self):
        medidas = medir(vertices=12, repeticoes=1)
        self.assertEqual(len(medidas), 16)
        self.assertTrue(all(m.bytes_retidos > 0 for m in medidas))
        for caso in {m.caso for m in medidas}:
            grupo = [m for m in medidas if m.caso == caso]
            self.assertEqual({m.armazenamento for m in grupo}, set(REPRESENTACOES))
            self.assertEqual(len({(m.vertices, m.arestas) for m in grupo}), 1)
            self.assertTrue(
                all((m.dijkstra_us is not None) == (caso == "ruas") for m in grupo)
            )
        with self.assertRaises(ValueError):
            medir(vertices=3)

    def test_interface_de_terminal(self):
        resultado = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "tarefa10_grafos",
                "--armazenamento",
                "matriz-incidencia",
                "ruas",
                "--destino",
                "E",
            ],
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=True,
        )
        self.assertIn("A → C → B → D → E (800 m)", resultado.stdout)
