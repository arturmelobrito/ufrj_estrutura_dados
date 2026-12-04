"""Percursos e caminhos sobre qualquer representação."""

from collections import deque
from heapq import heappop, heappush
from itertools import count

from .grafos import Chave, Grafo


_SEM_DESTINO = object()


def _pais_largura(grafo: Grafo, origem: Chave, destino: Chave = _SEM_DESTINO):
    grafo.vertice(origem)
    pais = {origem: origem}
    fila = deque([origem])
    while fila:
        atual = fila.popleft()
        if destino is not _SEM_DESTINO and atual == destino:
            break
        for vizinho, _ in grafo.vizinhos(atual):
            if vizinho not in pais:
                pais[vizinho] = atual
                fila.append(vizinho)
    return pais


def bfs(grafo: Grafo, origem: Chave) -> list[Chave]:
    """Retorna o percurso em largura dos alcançáveis a partir de origem."""
    return list(_pais_largura(grafo, origem))


def dfs(grafo: Grafo, origem: Chave) -> list[Chave]:
    """Percurso pré-ordem em profundidade, com pilha de iteradores."""
    grafo.vertice(origem)
    ordem = [origem]
    vistos = {origem}
    pilha = [grafo.vizinhos(origem)]
    while pilha:
        for vizinho, _ in pilha[-1]:
            if vizinho not in vistos:
                vistos.add(vizinho)
                ordem.append(vizinho)
                pilha.append(grafo.vizinhos(vizinho))
                break
        else:
            pilha.pop()
    return ordem


def _caminho(origem: Chave, destino: Chave, pais: dict[Chave, Chave]) -> list[Chave]:
    caminho = [destino]
    while caminho[-1] != origem:
        caminho.append(pais[caminho[-1]])
    return caminho[::-1]


def caminho_largura(grafo: Grafo, origem: Chave, destino: Chave) -> list[Chave] | None:
    """Retorna a cadeia com menos arestas ou None quando inalcançável."""
    grafo.vertice(destino)
    pais = _pais_largura(grafo, origem, destino)
    if destino in pais:
        return _caminho(origem, destino, pais)
    return None


def dijkstra(
    grafo: Grafo, origem: Chave, destino: Chave
) -> tuple[float, list[Chave]] | None:
    """Retorna custo e caminho mínimo para pesos não negativos."""
    grafo.vertice(origem)
    grafo.vertice(destino)
    if any(aresta.peso < 0 for aresta in grafo.arestas):
        raise ValueError("Dijkstra requer pesos não negativos.")
    distancias = {origem: 0.0}
    pais = {origem: origem}
    desempates = count()
    fila = [(0.0, next(desempates), origem)]
    while fila:
        distancia, _, atual = heappop(fila)
        if distancia != distancias[atual]:
            continue
        if atual == destino:
            return distancia, _caminho(origem, destino, pais)
        for vizinho, aresta in grafo.vizinhos(atual):
            alternativa = distancia + aresta.peso
            if vizinho not in distancias or alternativa < distancias[vizinho]:
                distancias[vizinho] = alternativa
                pais[vizinho] = atual
                heappush(fila, (alternativa, next(desempates), vizinho))
    return None
