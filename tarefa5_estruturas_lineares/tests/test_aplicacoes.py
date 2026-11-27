from base64 import b64decode
from datetime import datetime, timedelta
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from xml.etree.ElementTree import parse

from tarefa5_estruturas_lineares.__main__ import (
    ConsoleBandejao,
    ConsoleEditor,
    ler_argumentos,
)
from tarefa5_estruturas_lineares.bandejao import Bandejao
from tarefa5_estruturas_lineares.geometria import EditorFiguras, Figura
from tarefa5_estruturas_lineares.indice import IndiceInvertido, Posicao
from tarefa5_estruturas_lineares.visualizacao import abrir_svg

QUADRADO = [(0, 0), (2, 0), (2, 2), (0, 2)]
SVG = {"svg": "http://www.w3.org/2000/svg"}


class TesteIndice(unittest.TestCase):
    def test_arquivo_utf8_posicoes_e_termos_ausentes(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta, "entrada.txt")
            caminho.write_text(
                "Árvore, árvore!\n\numa ÁRVORE_42. İSTANBUL\n", encoding="utf-8-sig"
            )
            indice = IndiceInvertido.de_arquivo(caminho)
            self.assertEqual(
                indice.buscar("ÁRVORE"), (Posicao(1, 1), Posicao(1, 2), Posicao(3, 2))
            )
            self.assertEqual(indice.buscar("42"), (Posicao(3, 3),))
            self.assertEqual(indice.buscar("i̇stanbul"), (Posicao(3, 4),))
            self.assertEqual(indice.buscar("ausente"), ())
            caminho.write_text("", encoding="utf-8")
            self.assertEqual(IndiceInvertido.de_arquivo(caminho).buscar("árvore"), ())


class TesteGeometria(unittest.TestCase):
    def test_figuras_abertas_fechadas_e_perimetro(self):
        aberta = Figura([(0, 0), (3, 0), (3, 4)])
        fechada = Figura([(0, 0), (3, 0), (3, 4), (0, 0)])
        self.assertFalse(aberta.fechada)
        self.assertTrue(fechada.fechada)
        self.assertEqual(
            (len(fechada), aberta.perimetro(), fechada.perimetro()), (3, 7, 12)
        )
        self.assertIs(fechada._vertices._fim.proximo, fechada._vertices._inicio)

    def test_intersecoes_sobreposicoes_e_coordenadas_invalidas(self):
        for vertices, fechada in [
            ([(0, 0), (2, 2), (0, 2), (2, 0)], False),
            ([(0, 0), (2, 0), (1, 0)], False),
            ([(0, 0), (3, 0), (3, 2), (1, 0)], False),
            ([(0, 0), (1, 0), (2, 0)], True),
            ([(0, 0), (float("inf"), 1)], False),
            ([(0, 0)], False),
        ]:
            with self.subTest(vertices=vertices, fechada=fechada):
                with self.assertRaises(ValueError):
                    Figura(vertices, fechada=fechada)

    def test_edicao_individual_subsequencia_toda_e_validacao_atomica(self):
        figura = Figura(QUADRADO, fechada=True)
        figura.transladar((0, -1), 0, 1)
        self.assertEqual(list(figura)[0], (0, -1))
        figura.substituir([(0, 0)], 0, 1)
        figura.escalar(2, 1, 3)
        self.assertEqual(list(figura), [(0, 0), (4, 0), (4, 4), (0, 2)])
        figura.transladar((3, 5))
        antes = list(figura)
        with self.assertRaises(ValueError):
            figura.substituir([(6, 10)], 1, 2)
        with self.assertRaises(ValueError):
            figura.escalar(0)
        with self.assertRaises(IndexError):
            figura.transladar((1, 2), -1, 2)
        self.assertEqual(list(figura), antes)
        figura.escalar(0.5, centro=(3, 5))
        self.assertEqual(list(figura)[1], (5, 5))

    def test_concatenacao_das_duas_orientacoes(self):
        a = Figura(QUADRADO, fechada=True)
        b = [(3, 0), (5, 0), (5, 2), (3, 2)]
        for vertices, lado in [(b, 3), (b[::-1], 3)]:
            resultado = a.concatenar(1, Figura(vertices, fechada=True), lado)
            self.assertEqual(list(resultado), [(0, 2), (0, 0), (5, 0), (5, 2)])
            self.assertEqual(resultado.perimetro(), 14)
        with self.assertRaises(ValueError):
            a.concatenar(1, a, 3)
        with self.assertRaises(ValueError):
            a.concatenar(1, Figura(b), 0)

    def test_concatenacao_funde_a_ligacao_alinhada_com_uma_lateral(self):
        a = Figura([(2, 3), (3, 4), (1, 4), (0, 3), (0, 0), (2, 0)], fechada=True)
        b = Figura([(3, 1), (5, 1), (5, 3), (3, 3)], fechada=True)
        uniao = a.concatenar(5, b, 3)
        self.assertEqual(
            list(uniao),
            [(2, 3), (3, 4), (1, 4), (0, 3), (0, 0), (2, 0), (3, 1), (5, 1), (5, 3)],
        )
        self.assertEqual(b.quantidade_lados, 4)

    def test_edicoes_simplificam_o_contorno_inclusive_no_fechamento(self):
        vertices = [(1, 0), (2, 0), (2, 2), (0, 2), (0, 0)]
        casos = (
            (lambda f: f.substituir([(2, 2)], 2, 3), [(2, 0), (2, 2), (0, 2), (0, 0)]),
            (lambda f: f.transladar((1, 2)), [(3, 2), (3, 4), (1, 4), (1, 2)]),
            (lambda f: f.escalar(2), [(4, 0), (4, 4), (0, 4), (0, 0)]),
        )
        for editar, esperado in casos:
            figura = Figura(vertices, fechada=True)
            self.assertEqual(list(figura), vertices)
            editar(figura)
            self.assertEqual(list(figura), esperado)

        aberta = Figura([(0, 0), (1, 0), (2, 0), (3, 0)])
        aberta.transladar((0, 1))
        self.assertEqual(list(aberta), [(0, 1), (3, 1)])

    def test_sweep_inclui_trajetoria_e_preserva_figura_em_caso_de_falha(self):
        figura = Figura(QUADRADO, fechada=True)
        figura.sweep(1, [(10, 5), (11, 6), (13, 6)])
        self.assertEqual(
            list(figura),
            [(0, 0), (2, 0), (3, 1), (5, 1), (5, 3), (3, 3), (2, 2), (0, 2)],
        )
        lateral = Figura(QUADRADO, fechada=True)
        lateral.sweep(3, [(0, 0), (-2, 0)])
        self.assertEqual(list(lateral), [(-2, 0), (2, 0), (2, 2), (-2, 2)])
        self.assertEqual(lateral.perimetro(), 12)
        aberta = Figura([(0, 0), (0, 2)])
        aberta.sweep(0, [(0, 0), (2, 0)])
        self.assertEqual(list(aberta), [(0, 0), (2, 0), (2, 2), (0, 2)])
        antes = list(figura)
        with self.assertRaises(ValueError):
            figura.sweep(0, [(0, 0), (0, 2)])
        self.assertEqual(list(figura), antes)

    def test_sweep_funde_prolongamentos_e_preserva_a_curva(self):
        reta = Figura(QUADRADO, fechada=True)
        reta.sweep(2, [(0, 0), (0, 1), (0, 2)])
        self.assertEqual(list(reta), [(0, 0), (2, 0), (2, 4), (0, 4)])
        self.assertEqual(reta.quantidade_lados, 4)

        curva = Figura(QUADRADO, fechada=True)
        curva.sweep(2, [(0, 0), (0, 1), (1, 2)])
        self.assertEqual(
            list(curva), [(0, 0), (2, 0), (2, 3), (3, 4), (1, 4), (0, 3)]
        )
        self.assertEqual(curva.quantidade_lados, 6)

        trilha = Figura(QUADRADO, fechada=True)
        trilha.sweep(1, [(0, 0), (1, 1), (2, 2), (3, 2)])
        self.assertEqual(
            list(trilha), [(0, 0), (2, 0), (4, 2), (5, 2), (5, 4), (4, 4), (2, 2), (0, 2)]
        )

    def test_sweep_verifica_cada_ponta_e_rejeita_o_sentido_oposto(self):
        inclinada = Figura([(0, 0), (1, 1), (1, 3), (0, 3)], fechada=True)
        inclinada.sweep(1, [(0, 0), (1, 1)])
        self.assertEqual(list(inclinada), [(0, 0), (2, 2), (2, 4), (1, 3), (0, 3)])

        quadrado = Figura(QUADRADO, fechada=True)
        with self.assertRaisesRegex(ValueError, "sobrepõem"):
            quadrado.sweep(2, [(0, 0), (0, -1)])
        self.assertEqual(list(quadrado), QUADRADO)

    def test_colecao_importacao_e_svg(self):
        with TemporaryDirectory() as pasta:
            entrada = Path(pasta, "figuras.csv")
            entrada.write_text(
                "figura,fechada,x,y\n"
                "linha,0,0,0\nlinha,0,3,4\n"
                "triângulo,1,0,0\ntriângulo,1,0,2\ntriângulo,1,2,0\n",
                encoding="utf-8",
            )
            editor = EditorFiguras()
            self.assertEqual(editor.importar_csv(entrada, "linha"), ("linha",))
            self.assertEqual(editor.obter("linha").perimetro(), 5)
            with self.assertRaises(ValueError):
                editor.importar_csv(entrada)
            self.assertEqual(editor.nomes(), ("linha",))
            editor.remover("linha")
            self.assertEqual(editor.importar_csv(entrada), ("linha", "triângulo"))
            svg = parse(editor.desenhar(Path(pasta, "figuras.svg")))
            self.assertIsNotNone(svg.find("svg:polyline", SVG))
            self.assertIsNotNone(svg.find("svg:polygon", SVG))
            editor.criar("outro", [(3, 0), (5, 0), (3, 2)], fechada=True)
            soma = editor.concatenar("soma", "triângulo", 1, "outro", 2)
            self.assertEqual(list(soma), [(0, 0), (0, 2), (3, 2), (5, 0)])
            entrada.write_text(
                "figura,fechada,x,y\nboa,0,0,0\nboa,0,1,1\nruim,0,1,1\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                editor.importar_csv(entrada)
            self.assertNotIn("boa", editor.nomes())

    def test_svg_magnitude_extrema_preserva_segmento(self):
        with TemporaryDirectory() as pasta:
            editor = EditorFiguras()
            editor.criar("distante", [(1e308, 0), (1e308, 1e-310)])
            svg = parse(editor.desenhar(Path(pasta, "figura.svg")))
            self.assertEqual(
                svg.find("svg:polyline", SVG).get("points"),
                "30.000000,570.000000 30.000000,30.000000",
            )


class TesteBandejao(unittest.TestCase):
    def setUp(self):
        self.base = datetime(2026, 11, 27, 12)
        self.agora = self.base
        self.fila = Bandejao(3, limiar_minutos=1, relogio=lambda: self.agora)

    def test_estimativa_e_contador(self):
        self.assertEqual(self.fila.estimativa().minutos_restantes, 0)
        self.fila.entrar("Ana")
        self.assertEqual(self.fila.estimativa().minutos_restantes, 3)
        self.assertEqual(self.fila.entrar("Bia").posicao, 2)
        self.agora += timedelta(minutes=1)
        bia = self.fila.contagem("Bia")
        self.assertEqual(bia.agora, self.agora)
        self.assertEqual(bia.retirada, self.base + timedelta(minutes=3))
        self.assertEqual(bia.minutos_restantes, 2)
        self.agora += timedelta(minutes=3)
        self.assertEqual(self.fila.contagem("Bia").minutos_restantes, 0)

    def test_desistencia_e_ausencia(self):
        for pessoa in ("Ana", "Bia", "Caio", "Dani"):
            self.fila.entrar(pessoa)
        self.assertEqual(self.fila.desistir("Bia").usuario, "Bia")
        self.assertEqual(
            self.fila.contagem("Caio").retirada, self.base + timedelta(minutes=3)
        )
        self.assertEqual(self.fila.faltou().usuario, "Ana")
        self.assertEqual(self.fila.contagem("Caio").retirada, self.base)
        self.assertEqual(
            self.fila.contagem("Dani").retirada, self.base + timedelta(minutes=3)
        )
        self.assertEqual(self.fila.atender().usuario, "Caio")
        self.assertEqual(self.fila.faltou().usuario, "Dani")
        self.agora += timedelta(minutes=20)
        self.assertEqual(self.fila.entrar("Bia").retirada, self.agora)
        self.assertEqual(self.fila.desistir("Bia").usuario, "Bia")
        self.assertEqual(len(self.fila), 0)

    def test_adiantamento_atraso_e_limiar(self):
        for pessoa in ("Ana", "Bia", "Caio", "Dani", "Eli"):
            self.fila.entrar(pessoa)
        self.agora = self.base + timedelta(minutes=2)
        self.assertEqual(self.fila.atender().usuario, "Ana")
        self.assertEqual(
            self.fila.contagem("Bia").retirada, self.base + timedelta(minutes=5)
        )
        self.agora = self.base + timedelta(minutes=4)
        self.assertEqual(self.fila.atender().usuario, "Bia")
        self.assertEqual(
            self.fila.contagem("Caio").retirada, self.base + timedelta(minutes=7)
        )
        self.agora = self.base + timedelta(minutes=7, seconds=30)
        self.assertEqual(self.fila.atender().usuario, "Caio")
        self.assertEqual(
            self.fila.contagem("Dani").retirada, self.base + timedelta(minutes=10)
        )
        self.assertEqual([p.usuario for p, _ in self.fila.contagens()], ["Dani", "Eli"])

    def test_erros_e_contador_ao_vivo(self):
        for operacao in (self.fila.atender, self.fila.faltou):
            with self.assertRaises(IndexError):
                operacao()
        with self.assertRaises(KeyError):
            self.fila.desistir("Bia")
        with self.assertRaises(ValueError):
            Bandejao(0)
        self.fila.entrar("Ana")
        self.fila.entrar("Bia")
        with self.assertRaises(ValueError):
            self.fila.entrar("Bia")
        console = ConsoleBandejao(self.fila)
        console.stdout = StringIO()

        def avancar(_):
            self.agora += timedelta(minutes=3)

        with patch(
            "tarefa5_estruturas_lineares.__main__.sleep", side_effect=avancar
        ) as pausa:
            console.onecmd("acompanhar Bia")
        pausa.assert_called_once_with(1)
        self.assertIn("3.00 min restantes", console.stdout.getvalue())
        self.assertIn("0.00 min restantes", console.stdout.getvalue())


class TesteTerminal(unittest.TestCase):
    def test_desenhar_com_origem_inclui_o_ponto_no_enquadramento(self):
        with TemporaryDirectory() as pasta:
            svg = Path(pasta, "figura.svg")
            console = ConsoleEditor()
            console.stdout = StringIO()
            console.onecmd("criar reta aberta 5,2 7,4")
            with patch("tarefa5_estruturas_lineares.__main__.abrir_svg") as abrir:
                console.onecmd(f'desenhar "{svg}" reta --origem --abrir')
            abrir.assert_called_once_with(svg.resolve())
            desenho = parse(svg)
            origem = desenho.find("svg:g[@id='origem']", SVG)
            ponto = origem.find("svg:circle", SVG)
            self.assertEqual(origem.find("svg:text", SVG).text, "(0, 0)")
            self.assertEqual(float(ponto.get("cx")), 30)
            self.assertAlmostEqual(float(ponto.get("cy")), 30 + 4 * 540 / 7, places=5)
            self.assertEqual(
                desenho.find("svg:polyline", SVG).get("points"),
                "415.714286,184.285714 570.000000,30.000000",
            )
            console.onecmd(f'desenhar "{svg}" reta')
            self.assertIsNone(parse(svg).find("svg:g[@id='origem']", SVG))

    def test_desenhar_numera_inclusive_o_lado_de_fechamento(self):
        with TemporaryDirectory() as pasta:
            svg = Path(pasta, "quadrado.svg")
            console = ConsoleEditor()
            console.stdout = StringIO()
            console.onecmd("criar q fechada 0,0 2,0 2,2 0,2")
            console.onecmd(f'desenhar "{svg}" q')
            rotulos = parse(svg).findall(".//svg:text", SVG)
            self.assertEqual([rotulo.text for rotulo in rotulos], ["0", "1", "2", "3"])
            self.assertEqual(
                [(float(r.get("x")), float(r.get("y"))) for r in rotulos],
                [(300, 581), (581, 300), (300, 19), (19, 300)],
            )

    def test_desenhar_seleciona_varias_figuras_ou_toda_a_colecao(self):
        with TemporaryDirectory() as pasta:
            svg = Path(pasta, "figuras.svg")
            console = ConsoleEditor()
            console.stdout = StringIO()
            console.onecmd('criar "linha aberta" aberta 0,0 1,0 1,1')
            console.onecmd("criar quadrado fechada 3,0 4,0 4,1 3,1")
            console.onecmd("criar outra aberta 6,0 7,0")
            with patch("tarefa5_estruturas_lineares.__main__.abrir_svg") as abrir:
                console.onecmd(f'desenhar "{svg}" "linha aberta" quadrado --abrir')
            abrir.assert_called_once_with(svg.resolve())
            selecionadas = parse(svg)
            self.assertEqual(
                [t.text for t in selecionadas.findall(".//svg:title", SVG)],
                ["linha aberta", "quadrado"],
            )
            self.assertEqual(
                [r.text for r in selecionadas.findall(".//svg:text", SVG)],
                ["0", "1", "0", "1", "2", "3"],
            )
            console.onecmd(f'desenhar "{svg}"')
            colecao = parse(svg)
            self.assertEqual(
                [t.text for t in colecao.findall(".//svg:title", SVG)],
                ["linha aberta", "quadrado", "outra"],
            )
            self.assertEqual(colecao.findall(".//svg:text", SVG), [])

    def test_desenhar_salva_nome_simples_na_pasta_de_desenhos(self):
        with TemporaryDirectory() as pasta:
            desenhos = Path(pasta, "desenhos")
            console = ConsoleEditor()
            console.stdout = StringIO()
            console.onecmd("criar q aberta 0,0 1,1")
            alvo = "tarefa5_estruturas_lineares.geometria._PASTA_DESENHOS"
            with patch(alvo, desenhos):
                console.onecmd('desenhar "minha figura.svg" q')
            svg = desenhos / "minha figura.svg"
            self.assertIsNotNone(parse(svg).find("svg:polyline", SVG))
            self.assertIn(str(svg.resolve()), console.stdout.getvalue())

    def test_caminhos_do_windows_com_barras_e_espacos(self):
        with patch("sys.platform", "win32"):
            self.assertEqual(
                ler_argumentos(r'"C:\Minhas figuras\união.svg" uniao --abrir'),
                [r"C:\Minhas figuras\união.svg", "uniao", "--abrir"],
            )
            self.assertEqual(
                ler_argumentos(r".\exemplos\figuras.csv"),
                [r".\exemplos\figuras.csv"],
            )

    def test_salva_svg_mesmo_quando_visualizador_falha(self):
        with TemporaryDirectory() as pasta:
            svg = Path(pasta, "minha figura.svg")
            console = ConsoleEditor()
            console.stdout = StringIO()
            console.onecmd("criar q aberta 0,0 1,1")
            alvo = "tarefa5_estruturas_lineares.__main__.abrir_svg"
            with patch(alvo, return_value=False) as abrir:
                console.onecmd(f'desenhar "{svg}" q --abrir')
            self.assertTrue(svg.is_file())
            abrir.assert_called_once_with(svg.resolve())
            self.assertIn("SVG salvo.", console.stdout.getvalue())

    def test_tres_pontos_de_entrada(self):
        def executar(*args, comandos=None):
            return subprocess.run(
                [sys.executable, "-m", "tarefa5_estruturas_lineares", *args],
                input=comandos,
                capture_output=True,
                encoding="utf-8",
                env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                check=True,
                timeout=10,
            ).stdout

        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta, "entrada.txt")
            arquivo.write_text("um dois um", encoding="utf-8")
            self.assertIn("um: (1, 1), (1, 3)", executar("indice", str(arquivo), "um"))
            svg = Path(pasta, "quadrado.svg")
            saida = executar(
                "editor",
                comandos=(
                    f'criar q fechada 0,0 1,0 1,1 0,1\nperimetro q\ndesenhar "{svg}"\nsair\n'
                ),
            )
            self.assertIn("figuras> 4", saida)
            self.assertTrue(svg.exists())
            saida = executar(
                "bandejao",
                "--media",
                "2",
                comandos=("entrar Ana\nentrar Bia\nfila\nfaltou\natender\nsair\n"),
            )
            self.assertIn("Bia: posição 2 | 2.00 min restantes", saida)
            self.assertIn("bandejão> Ana", saida)
            self.assertIn("bandejão> Bia", saida)


class TesteVisualizacao(unittest.TestCase):
    def test_wsl_converte_o_caminho_e_abre_pelo_windows(self):
        svg = Path("união d'arte.svg").resolve()
        caminho_windows = r"\\wsl.localhost\Ubuntu\tmp\união d'arte.svg"
        conversao = subprocess.CompletedProcess([], 0, stdout=caminho_windows + "\n")
        abertura = subprocess.CompletedProcess([], 0)
        alvo = "tarefa5_estruturas_lineares.visualizacao.subprocess.run"
        with (
            patch("sys.platform", "linux"),
            patch(
                "tarefa5_estruturas_lineares.visualizacao.release",
                return_value="microsoft-standard-WSL2",
            ),
            patch(alvo, side_effect=[conversao, abertura]) as executar,
        ):
            self.assertTrue(abrir_svg(svg))
        argumentos_wsl = executar.call_args_list[0].args[0]
        argumentos_windows = executar.call_args_list[1].args[0]
        self.assertEqual(argumentos_wsl, ["wslpath", "-w", str(svg)])
        self.assertEqual(argumentos_windows[0], "powershell.exe")
        comando = b64decode(argumentos_windows[-1]).decode("utf-16-le")
        self.assertIn(caminho_windows.replace("'", "''"), comando)

    def test_windows_abre_svg_com_aplicativo_associado(self):
        svg = Path("união.svg").resolve()
        with (
            patch("sys.platform", "win32"),
            patch("os.startfile", create=True) as iniciar,
        ):
            self.assertTrue(abrir_svg(svg))
        iniciar.assert_called_once_with(svg)
