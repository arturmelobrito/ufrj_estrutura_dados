"""Exemplos de rede, mapa de ruas, autômato e MER."""

from dataclasses import dataclass
from string import digits

from .grafos import Digrafo, Grafo, Hipergrafo, Multigrafo


@dataclass(frozen=True, slots=True)
class Posicao:
    nome: str
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class Estado:
    final: bool = False


def rede(armazenamento: str = "adjacencia") -> Grafo:
    grafo = Grafo(armazenamento)
    pessoas = {
        "Ana": (125, 220),
        "Bruno": (295, 110),
        "Lia": (295, 345),
        "Caio": (510, 140),
        "Dora": (630, 315),
        "Eva": (620, 85),
    }
    for nome, (x, y) in pessoas.items():
        grafo.adicionar_vertice(nome, Posicao(nome, x, y))
    amigos = [
        ("Ana", "Bruno"),
        ("Ana", "Lia"),
        ("Bruno", "Caio"),
        ("Lia", "Caio"),
        ("Caio", "Dora"),
    ]
    for origem, destino in amigos:
        grafo.adicionar_aresta(origem, destino)
    return grafo


def ruas(armazenamento: str = "adjacencia") -> Digrafo:
    grafo = Digrafo(armazenamento)
    locais = {
        "A": Posicao("Praça", 95, 245),
        "B": Posicao("Biblioteca", 350, 115),
        "C": Posicao("Estação", 310, 355),
        "D": Posicao("Museu", 555, 205),
        "E": Posicao("Parque", 665, 365),
    }
    for chave, posicao in locais.items():
        grafo.adicionar_vertice(chave, posicao)
    for origem, destino, metros in [
        ("A", "B", 400),
        ("A", "C", 200),
        ("C", "B", 100),
        ("B", "D", 300),
        ("C", "D", 800),
        ("D", "E", 200),
    ]:
        grafo.adicionar_aresta(origem, destino, peso=metros)
    return grafo


def automato(armazenamento: str = "adjacencia") -> Multigrafo:
    grafo = Multigrafo(armazenamento, dirigido=True)
    for i in range(9):
        grafo.adicionar_vertice(f"q{i}", Estado(i == 8))
    transicoes = (
        (0, 1, "+"),
        (0, 1, "-"),
        (0, 2, digits),
        (0, 3, "."),
        (1, 2, digits),
        (1, 3, "."),
        (2, 2, digits),
        (2, 4, "."),
        (2, 6, "e"),
        (2, 6, "E"),
        (3, 5, digits),
        (4, 5, digits),
        (4, 6, "e"),
        (4, 6, "E"),
        (5, 5, digits),
        (5, 6, "e"),
        (5, 6, "E"),
        (6, 7, "+"),
        (6, 7, "-"),
        (6, 8, digits),
        (7, 8, digits),
        (8, 8, digits),
    )
    for origem, destino, caracteres in transicoes:
        grafo.adicionar_aresta(f"q{origem}", f"q{destino}", rotulo=caracteres)
    return grafo


def validar_numero(texto: str, grafo: Multigrafo | None = None) -> bool:
    if grafo is None:
        grafo = automato()
    atual = "q0"
    for caractere in texto:
        seguinte = next(
            (
                aresta.extremidades[1]
                for aresta in grafo.saidas(atual)
                if caractere in aresta.rotulo
            ),
            None,
        )
        if seguinte is None:
            return False
        atual = seguinte
    return grafo.vertice(atual).registro.final


def mer(armazenamento: str = "adjacencia") -> Hipergrafo:
    grafo = Hipergrafo(armazenamento)
    entidades = {
        "Pessoa": (118, 120),
        "Projeto": (630, 127),
        "Papel": (112, 360),
        "Instituição": (621, 374),
    }
    for nome, (x, y) in entidades.items():
        grafo.adicionar_vertice(nome, Posicao(nome, x, y))
    grafo.adicionar_aresta("Pessoa", "Projeto", "Papel", rotulo="Alocação")
    grafo.adicionar_aresta(
        "Pessoa", "Projeto", "Papel", "Instituição", rotulo="Convênio"
    )
    return grafo
