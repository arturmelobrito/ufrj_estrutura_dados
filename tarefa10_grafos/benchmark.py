"""Compara as representações usando os mesmos vértices e relações."""

from dataclasses import dataclass
from random import Random
from statistics import median
from time import perf_counter_ns
import tracemalloc

from .algoritmos import bfs, dfs, dijkstra
from .grafos import Digrafo, Grafo, Hipergrafo, Multigrafo, REPRESENTACOES


@dataclass(frozen=True, slots=True)
class Medida:
    caso: str
    armazenamento: str
    vertices: int
    arestas: int
    bytes_retidos: int
    bfs_us: float
    dfs_us: float
    dijkstra_us: float | None


def _casos(n: int, semente: int):
    rng = Random(semente)
    cadeia = [(i, i + 1) for i in range(n - 1)]
    extras = [
        (origem, destino)
        for origem in range(n)
        for destino in ((origem + rng.randint(2, 10)) % n,)
        if destino not in (origem, (origem + 1) % n)
    ]
    rede = list(dict.fromkeys(tuple(sorted(arco)) for arco in cadeia + extras))
    ruas = list(dict.fromkeys(cadeia + extras))
    multi = cadeia + cadeia[::2] + [(i, i) for i in range(0, n, 3)]
    hiper = [tuple(range(i, min(i + 3 + (i // 2) % 2, n))) for i in range(0, n - 1, 2)]
    return (
        ("rede", Grafo, rede),
        ("ruas", Digrafo, ruas),
        ("multigrafo", Multigrafo, multi),
        ("hipergrafo", Hipergrafo, hiper),
    )


def _tempo_us(operacao, repeticoes: int) -> float:
    operacao()
    tempos = []
    for _ in range(repeticoes):
        inicio = perf_counter_ns()
        operacao()
        tempos.append(perf_counter_ns() - inicio)
    return median(tempos) / 1000


def _montar(classe, armazenamento: str, vertices: int, arestas):
    grafo = (
        Multigrafo(armazenamento, dirigido=True)
        if classe is Multigrafo
        else classe(armazenamento)
    )
    for chave in range(vertices):
        grafo.adicionar_vertice(chave)
    for indice, extremos in enumerate(arestas):
        grafo.adicionar_aresta(*extremos, peso=indice % 13 + 1)
    return grafo


def medir(vertices: int = 120, repeticoes: int = 9, semente: int = 10) -> list[Medida]:
    """Mede bytes retidos após construir e mediana dos percursos aquecidos."""
    if vertices < 4 or repeticoes < 1:
        raise ValueError("Use pelo menos quatro vértices e uma repetição.")
    resultados = []
    for caso, classe, arestas in _casos(vertices, semente):
        for armazenamento in REPRESENTACOES:
            _montar(classe, armazenamento, vertices, arestas)
            tracemalloc.start()
            try:
                grafo = _montar(classe, armazenamento, vertices, arestas)
                retidos, _ = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            largura = _tempo_us(lambda: bfs(grafo, 0), repeticoes)
            profundidade = _tempo_us(lambda: dfs(grafo, 0), repeticoes)
            menor = (
                _tempo_us(lambda: dijkstra(grafo, 0, vertices - 1), repeticoes)
                if caso == "ruas"
                else None
            )
            resultados.append(
                Medida(
                    caso,
                    armazenamento,
                    vertices,
                    len(arestas),
                    retidos,
                    largura,
                    profundidade,
                    menor,
                )
            )
    return resultados
