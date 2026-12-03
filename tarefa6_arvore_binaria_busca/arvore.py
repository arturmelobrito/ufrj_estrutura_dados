"""ABB por pares (chave, registro), com balanceamento AVL opcional."""

from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

K = TypeVar("K")
R = TypeVar("R")


@dataclass(slots=True)
class No(Generic[K, R]):
    chave: K
    registro: R
    esquerda: "No[K, R] | None" = None
    direita: "No[K, R] | None" = None
    altura: int = 1


def _altura(no: No | None) -> int:
    return no.altura if no is not None else 0


def _atualizar_altura(no: No) -> None:
    no.altura = 1 + max(_altura(no.esquerda), _altura(no.direita))


def _girar_esquerda(no: No) -> No:
    pivô = no.direita
    no.direita, pivô.esquerda = pivô.esquerda, no
    _atualizar_altura(no)
    _atualizar_altura(pivô)
    return pivô


def _girar_direita(no: No) -> No:
    pivô = no.esquerda
    no.esquerda, pivô.direita = pivô.direita, no
    _atualizar_altura(no)
    _atualizar_altura(pivô)
    return pivô


def _fator(no: No) -> int:
    return _altura(no.esquerda) - _altura(no.direita)


class ArvoreBinariaBusca(Generic[K, R]):
    def __init__(
        self,
        pares: Iterable[tuple[K, R]] = (),
        *,
        balancear: bool = False,
    ):
        self.raiz: No[K, R] | None = None
        self._tamanho = 0
        self._balancear = balancear
        for chave, registro in pares:
            self.inserir(chave, registro)

    def __len__(self) -> int:
        return self._tamanho

    @property
    def altura(self) -> int:
        return _altura(self.raiz)

    def _localizar(
        self, chave: K
    ) -> tuple[list[tuple[No[K, R], bool]], No[K, R] | None]:
        caminho = []
        no = self.raiz
        while no is not None:
            if chave < no.chave:
                caminho.append((no, False))
                no = no.esquerda
            elif no.chave < chave:
                caminho.append((no, True))
                no = no.direita
            else:
                break
        return caminho, no

    def _repor(
        self, caminho: list[tuple[No[K, R], bool]], ramo: No[K, R] | None
    ) -> None:
        for pai, direita in reversed(caminho):
            if direita:
                pai.direita = ramo
            else:
                pai.esquerda = ramo
            _atualizar_altura(pai)
            ramo = self._equilibrar(pai) if self._balancear else pai
        self.raiz = ramo

    @staticmethod
    def _equilibrar(no: No[K, R]) -> No[K, R]:
        fator = _fator(no)
        if fator > 1:
            if _fator(no.esquerda) < 0:
                no.esquerda = _girar_esquerda(no.esquerda)
            return _girar_direita(no)
        if fator < -1:
            if _fator(no.direita) > 0:
                no.direita = _girar_direita(no.direita)
            return _girar_esquerda(no)
        return no

    def inserir(self, chave: K, registro: R) -> None:
        caminho, no = self._localizar(chave)
        if no is not None:
            raise KeyError(chave)
        self._repor(caminho, No(chave, registro))
        self._tamanho += 1

    def buscar(self, chave: K) -> R:
        _, no = self._localizar(chave)
        if no is None:
            raise KeyError(chave)
        return no.registro

    def remover(self, chave: K) -> R:
        caminho, no = self._localizar(chave)
        if no is None:
            raise KeyError(chave)
        registro = no.registro
        if no.esquerda is not None and no.direita is not None:
            caminho.append((no, True))
            sucessor = no.direita
            while sucessor.esquerda is not None:
                caminho.append((sucessor, False))
                sucessor = sucessor.esquerda
            no.chave, no.registro = sucessor.chave, sucessor.registro
            no = sucessor
        substituto = no.esquerda if no.esquerda is not None else no.direita
        self._repor(caminho, substituto)
        self._tamanho -= 1
        return registro

    def limpar(self) -> None:
        """Desliga todos os nós iterativamente, inclusive em árvores degeneradas."""
        pilha = [] if self.raiz is None else [self.raiz]
        self.raiz = None
        self._tamanho = 0
        while pilha:
            no = pilha.pop()
            if no.esquerda is not None:
                pilha.append(no.esquerda)
            if no.direita is not None:
                pilha.append(no.direita)
            no.esquerda = no.direita = None

    def pre_ordem(self) -> Iterator[tuple[K, R]]:
        pilha = [] if self.raiz is None else [self.raiz]
        while pilha:
            no = pilha.pop()
            yield no.chave, no.registro
            if no.direita is not None:
                pilha.append(no.direita)
            if no.esquerda is not None:
                pilha.append(no.esquerda)

    def em_ordem(self) -> Iterator[tuple[K, R]]:
        return self._percorrer_intervalo(None, None)

    def intervalo(self, inicio: K, fim: K) -> Iterator[tuple[K, R]]:
        """Percorre inclusive os limites, podando subárvores fora da faixa."""
        return self._percorrer_intervalo(inicio, fim)

    def _percorrer_intervalo(
        self,
        inicio: K | None,
        fim: K | None,
    ) -> Iterator[tuple[K, R]]:
        pilha = []
        no = self.raiz
        while pilha or no is not None:
            while no is not None:
                if inicio is not None and no.chave < inicio:
                    no = no.direita
                else:
                    pilha.append(no)
                    no = no.esquerda
            if not pilha:
                break
            no = pilha.pop()
            if fim is not None and fim < no.chave:
                break
            yield no.chave, no.registro
            no = no.direita

    def pos_ordem(self) -> Iterator[tuple[K, R]]:
        pilha = [] if self.raiz is None else [(self.raiz, False)]
        while pilha:
            no, visitado = pilha.pop()
            if visitado:
                yield no.chave, no.registro
                continue
            pilha.append((no, True))
            if no.direita is not None:
                pilha.append((no.direita, False))
            if no.esquerda is not None:
                pilha.append((no.esquerda, False))

    def em_largura(self) -> Iterator[tuple[K, R]]:
        fila = deque()
        if self.raiz is not None:
            fila.append(self.raiz)
        while fila:
            no = fila.popleft()
            yield no.chave, no.registro
            if no.esquerda is not None:
                fila.append(no.esquerda)
            if no.direita is not None:
                fila.append(no.direita)

    def em_profundidade(self, ordem: str = "pre") -> Iterator[tuple[K, R]]:
        percursos = {
            "pre": self.pre_ordem,
            "simetrica": self.em_ordem,
            "pos": self.pos_ordem,
        }
        if ordem not in percursos:
            raise ValueError("Use pre, simetrica ou pos.")
        return percursos[ordem]()
