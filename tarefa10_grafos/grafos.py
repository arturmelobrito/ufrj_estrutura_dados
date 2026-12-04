"""Hierarquia de grafos e estratégias de armazenamento."""

from abc import ABC, abstractmethod
from collections.abc import Hashable, Iterator
from dataclasses import dataclass
import math

Chave = Hashable


@dataclass(frozen=True, slots=True)
class Vertice:
    chave: Chave
    registro: object


@dataclass(frozen=True, slots=True)
class Aresta:
    indice: int
    extremidades: tuple[Chave, ...]
    peso: float
    rotulo: str | None


class Armazenamento(ABC):
    def __init__(self, dirigido: bool):
        self.dirigido = dirigido
        self.arestas: list[Aresta] = []

    @abstractmethod
    def adicionar_vertice(self, chave: Chave) -> None:
        """Reserva a entrada do vértice, quando aplicável."""

    @abstractmethod
    def indexar(self, aresta: Aresta) -> None:
        """Registra as referências usadas na consulta local."""

    @abstractmethod
    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        """Visita cada aresta incidente de saída uma única vez."""

    def adicionar(self, aresta: Aresta) -> None:
        self.indexar(aresta)
        self.arestas.append(aresta)


class ListaArestas(Armazenamento):
    def adicionar_vertice(self, chave: Chave) -> None:
        pass

    def indexar(self, aresta: Aresta) -> None:
        pass

    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        for aresta in self.arestas:
            vertices = aresta.extremidades
            incide = chave == vertices[0] if self.dirigido else chave in vertices
            if incide:
                yield aresta


class ListaAdjacencia(Armazenamento):
    def __init__(self, dirigido: bool):
        super().__init__(dirigido)
        self._linhas: dict[Chave, list[Aresta]] = {}

    def adicionar_vertice(self, chave: Chave) -> None:
        self._linhas[chave] = []

    def indexar(self, aresta: Aresta) -> None:
        vertices = aresta.extremidades[:1] if self.dirigido else aresta.extremidades
        for chave in dict.fromkeys(vertices):
            self._linhas[chave].append(aresta)

    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        yield from self._linhas[chave]


class MatrizAdjacencia(Armazenamento):
    """Células guardam IDs, inclusive arestas paralelas e projeções de hiperligações."""

    def __init__(self, dirigido: bool):
        super().__init__(dirigido)
        self._indices: dict[Chave, int] = {}
        self._linhas: list[list[list[int] | None]] = []

    def adicionar_vertice(self, chave: Chave) -> None:
        self._indices[chave] = len(self._linhas)
        for linha in self._linhas:
            linha.append(None)
        self._linhas.append([None] * len(self._indices))

    def indexar(self, aresta: Aresta) -> None:
        vertices = aresta.extremidades
        if self.dirigido:
            self._marcar(vertices[0], vertices[1], aresta.indice)
            return
        membros = tuple(dict.fromkeys(vertices))
        if len(membros) == 1:
            self._marcar(membros[0], membros[0], aresta.indice)
            return
        for origem in membros:
            for destino in membros:
                if origem != destino:
                    self._marcar(origem, destino, aresta.indice)

    def _marcar(self, origem: Chave, destino: Chave, indice: int) -> None:
        linha = self._linhas[self._indices[origem]]
        coluna = self._indices[destino]
        if linha[coluna] is None:
            linha[coluna] = [indice]
        else:
            linha[coluna].append(indice)

    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        ids = {
            indice
            for celula in self._linhas[self._indices[chave]]
            if celula is not None
            for indice in celula
        }
        for indice in sorted(ids):
            yield self.arestas[indice]


class MatrizIncidencia(Armazenamento):
    """Cada coluna representa uma aresta, com -1 para a origem de um arco."""

    def __init__(self, dirigido: bool):
        super().__init__(dirigido)
        self._linhas: dict[Chave, list[int]] = {}

    def adicionar_vertice(self, chave: Chave) -> None:
        self._linhas[chave] = [0] * len(self.arestas)

    def indexar(self, aresta: Aresta) -> None:
        vertices = aresta.extremidades
        if self.dirigido and vertices[0] != vertices[1]:
            marcas = {vertices[0]: -1, vertices[1]: 1}
        elif len(vertices) == 2 and vertices[0] == vertices[1]:
            marcas = {vertices[0]: 2}
        else:
            marcas = dict.fromkeys(vertices, 1)
        for chave, linha in self._linhas.items():
            linha.append(marcas.get(chave, 0))

    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        for indice, marca in enumerate(self._linhas[chave]):
            incide = marca in (-1, 2) if self.dirigido else marca != 0
            if incide:
                yield self.arestas[indice]


REPRESENTACOES = {
    "arestas": ListaArestas,
    "adjacencia": ListaAdjacencia,
    "matriz-adjacencia": MatrizAdjacencia,
    "matriz-incidencia": MatrizIncidencia,
}


class Grafo:
    """Grafo simples não direcionado, com chaves hasháveis e registros livres."""

    def __init__(self, armazenamento: str = "adjacencia"):
        self._configurar(armazenamento, dirigido=False)

    def _configurar(self, armazenamento: str, *, dirigido: bool) -> None:
        if armazenamento not in REPRESENTACOES:
            raise ValueError(f"Representação desconhecida: {armazenamento}.")
        self.dirigido = dirigido
        self.armazenamento = armazenamento
        self._vertices: dict[Chave, Vertice] = {}
        self._dados = REPRESENTACOES[armazenamento](dirigido)

    @property
    def vertices(self) -> Iterator[Vertice]:
        return iter(self._vertices.values())

    @property
    def arestas(self) -> Iterator[Aresta]:
        return iter(self._dados.arestas)

    def adicionar_vertice(self, chave: Chave, registro: object = None) -> Vertice:
        if chave in self._vertices:
            raise ValueError(f"Vértice já existe: {chave!r}.")
        vertice = Vertice(chave, registro)
        self._dados.adicionar_vertice(chave)
        self._vertices[chave] = vertice
        return vertice

    def vertice(self, chave: Chave) -> Vertice:
        return self._vertices[chave]

    def adicionar_aresta(
        self,
        *vertices: Chave,
        peso: float = 1,
        rotulo: str | None = None,
    ) -> Aresta:
        for chave in vertices:
            self.vertice(chave)
        peso = float(peso)
        if not math.isfinite(peso):
            raise ValueError("O peso deve ser finito.")
        self._validar_extremidades(vertices)
        aresta = Aresta(len(self._dados.arestas), vertices, peso, rotulo)
        self._dados.adicionar(aresta)
        return aresta

    def _validar_extremidades(self, vertices: tuple[Chave, ...]) -> None:
        if len(vertices) != 2 or vertices[0] == vertices[1]:
            raise ValueError("Uma aresta simples liga dois vértices distintos.")
        origem, destino = vertices
        if any(vizinho == destino for vizinho, _ in self.vizinhos(origem)):
            raise ValueError("Já existe uma aresta entre esses vértices.")

    def saidas(self, chave: Chave) -> Iterator[Aresta]:
        self.vertice(chave)
        return self._dados.saidas(chave)

    def vizinhos(self, chave: Chave) -> Iterator[tuple[Chave, Aresta]]:
        for aresta in self.saidas(chave):
            extremos = aresta.extremidades
            if self.dirigido:
                yield extremos[1], aresta
            elif all(vertice == chave for vertice in extremos):
                yield chave, aresta
            else:
                for vertice in extremos:
                    if vertice != chave:
                        yield vertice, aresta


class Digrafo(Grafo):
    """Grafo simples com arcos orientados."""

    def __init__(self, armazenamento: str = "adjacencia"):
        self._configurar(armazenamento, dirigido=True)


class Multigrafo(Grafo):
    """Grafo com laços e paralelas. Pode ser direcionado ou não."""

    def __init__(self, armazenamento: str = "adjacencia", *, dirigido: bool = False):
        self._configurar(armazenamento, dirigido=dirigido)

    def _validar_extremidades(self, vertices: tuple[Chave, ...]) -> None:
        if len(vertices) != 2:
            raise ValueError("Uma aresta do multigrafo possui duas extremidades.")


class Hipergrafo(Grafo):
    """Cada hiperaresta conecta um conjunto não vazio de vértices."""

    def _validar_extremidades(self, vertices: tuple[Chave, ...]) -> None:
        membros = frozenset(vertices)
        if not membros or len(membros) != len(vertices):
            raise ValueError("Uma hiperaresta requer membros distintos.")
        if any(frozenset(a.extremidades) == membros for a in self.saidas(vertices[0])):
            raise ValueError("Já existe uma hiperaresta com esses membros.")
