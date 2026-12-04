"""Tabela indexada por uma lista, com duas estratégias de colisão."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

from .dispersao import UNIVERSAL, FuncaoHash

T = TypeVar("T")

METODOS = ("aberto", "encadeado")


class _Removido:
    pass


_REMOVIDO = _Removido()


@dataclass(slots=True)
class _Entrada(Generic[T]):
    chave: int
    dado: T
    proximo: "_Entrada[T] | None" = None


@dataclass(slots=True)
class _Local(Generic[T]):
    indice: int
    entrada: _Entrada[T] | None
    anterior: _Entrada[T] | None
    colisoes: int


class TabelaHash(Generic[T]):
    def __init__(
        self,
        capacidade: int = 32,
        *,
        funcao: FuncaoHash = UNIVERSAL,
        metodo: str = "aberto",
    ):
        if type(capacidade) is not int or capacidade < 2:
            raise ValueError("A capacidade deve ser um inteiro a partir de 2.")
        if metodo not in METODOS:
            raise ValueError(f"Método inválido: {metodo!r}.")
        if not callable(funcao):
            raise TypeError("Informe uma função de dispersão chamável.")
        self._funcao = funcao
        self._metodo = metodo
        self._vetor: list[_Entrada[T] | _Removido | None] = [None] * capacidade
        self._tamanho = 0
        self._ocupados = 0
        self._colisoes = 0
        self._redimensionamentos = 0

    @property
    def capacidade(self) -> int:
        return len(self._vetor)

    @property
    def colisoes(self) -> int:
        """Número de chaves diferentes encontradas nas chamadas de inserir."""
        return self._colisoes

    @property
    def redimensionamentos(self) -> int:
        return self._redimensionamentos

    def __len__(self) -> int:
        return self._tamanho

    def _localizar(self, chave: int) -> _Local[T]:
        if type(chave) is not int:
            raise TypeError("A chave deve ser um inteiro.")
        capacidade = self.capacidade
        inicio = self._funcao(chave, capacidade) % capacidade
        colisoes = 0
        if self._metodo == "encadeado":
            entrada = self._vetor[inicio]
            anterior = None
            while isinstance(entrada, _Entrada) and entrada.chave != chave:
                anterior, entrada = entrada, entrada.proximo
                colisoes += 1
            return _Local(inicio, entrada, anterior, colisoes)

        primeiro_removido = None
        for passo in range(capacidade):
            indice = (inicio + passo) % capacidade
            entrada = self._vetor[indice]
            if entrada is None:
                destino = indice if primeiro_removido is None else primeiro_removido
                return _Local(destino, None, None, colisoes)
            if entrada is _REMOVIDO:
                if primeiro_removido is None:
                    primeiro_removido = indice
            elif entrada.chave == chave:
                return _Local(indice, entrada, None, colisoes)
            else:
                colisoes += 1
        if primeiro_removido is None:
            raise RuntimeError("Tabela sem posição livre.")
        return _Local(primeiro_removido, None, None, colisoes)

    def _gravar(self, indice: int, entrada: _Entrada[T]) -> None:
        if self._metodo == "encadeado":
            entrada.proximo = self._vetor[indice]
        elif self._vetor[indice] is None:
            self._ocupados += 1
        self._vetor[indice] = entrada

    def _reorganizar(self, capacidade: int) -> None:
        nova = TabelaHash(capacidade, funcao=self._funcao, metodo=self._metodo)
        for chave, dado in self.itens():
            local = nova._localizar(chave)
            nova._gravar(local.indice, _Entrada(chave, dado))
        self._vetor = nova._vetor
        self._ocupados = nova._ocupados
        self._redimensionamentos += 1

    def inserir(self, chave: int, dado: T, *, substituir: bool = False) -> bool:
        """Insere uma chave inédita e devolve True. Duplicatas devolvem False."""
        local = self._localizar(chave)
        colisoes = local.colisoes
        if local.entrada is not None:
            if substituir:
                local.entrada.dado = dado
            self._colisoes += colisoes
            return False

        if (self._tamanho + 1) * 4 > self.capacidade * 3:
            self._reorganizar(self.capacidade * 2)
            local = self._localizar(chave)
        elif (
            self._metodo == "aberto"
            and self._vetor[local.indice] is None
            and (self._ocupados + 1) * 8 > self.capacidade * 7
        ):
            self._reorganizar(self.capacidade)
            local = self._localizar(chave)

        self._gravar(local.indice, _Entrada(chave, dado))
        self._tamanho += 1
        self._colisoes += colisoes
        return True

    def buscar(self, chave: int) -> T:
        local = self._localizar(chave)
        if local.entrada is None:
            raise KeyError(chave)
        return local.entrada.dado

    def remover(self, chave: int) -> T:
        local = self._localizar(chave)
        if local.entrada is None:
            raise KeyError(chave)
        if self._metodo == "aberto":
            self._vetor[local.indice] = _REMOVIDO
        elif local.anterior is None:
            self._vetor[local.indice] = local.entrada.proximo
        else:
            local.anterior.proximo = local.entrada.proximo
        self._tamanho -= 1
        return local.entrada.dado

    def itens(self) -> Iterator[tuple[int, T]]:
        """Percorre a tabela na ordem dos endereços e dos encadeamentos."""
        for entrada in self._vetor:
            while isinstance(entrada, _Entrada):
                yield entrada.chave, entrada.dado
                entrada = entrada.proximo
