"""Estruturas lineares encadeadas, com índices a partir de zero."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(eq=False, slots=True)
class _No(Generic[T]):
    item: T
    proximo: "_No[T] | None" = None


@dataclass(eq=False, slots=True)
class _NoDuplo(_No[T]):
    anterior: "_NoDuplo[T] | None" = None


class EstruturaLinear(ABC, Generic[T]):
    _tipo_no = _No

    def __init__(
        self,
        itens: Iterable[T] = (),
        *,
        chave: Callable[[T], object] | None = None,
        capacidade: int | None = None,
    ):
        if capacidade is not None and (
            not isinstance(capacidade, int) or capacidade < 0
        ):
            raise ValueError("A capacidade deve ser um inteiro não negativo.")
        self._chave = chave if chave is not None else lambda item: item
        self._capacidade = capacidade
        self._inicio = self._fim = None
        self._tamanho = 0
        self._busca = None
        for item in itens:
            self.inserir_fim(item)

    def __len__(self) -> int:
        return self._tamanho

    def vazia(self) -> bool:
        return len(self) == 0

    def cheia(self) -> bool:
        return self._capacidade is not None and len(self) == self._capacidade

    def _verificar_espaco(self, quantidade: int = 1) -> None:
        if self._capacidade is not None and len(self) + quantidade > self._capacidade:
            raise OverflowError("Capacidade da estrutura excedida.")

    def _validar_posicao(self, posicao: int, *, insercao: bool = False) -> None:
        limite = len(self) + int(insercao)
        if not isinstance(posicao, int):
            raise TypeError("A posição deve ser um inteiro.")
        if not 0 <= posicao < limite:
            raise IndexError(f"Posição fora dos limites: {posicao}.")

    def _nos(self, inicio=None) -> Iterator[_No[T]]:
        no = self._inicio if inicio is None else inicio
        while no is not None:
            yield no
            if no is self._fim:
                break
            no = no.proximo

    def __iter__(self) -> Iterator[T]:
        for no in self._nos():
            yield no.item

    def _no(self, posicao: int) -> _No[T]:
        if posicao == len(self) - 1:
            return self._fim
        no = self._inicio
        for _ in range(posicao):
            no = no.proximo
        return no

    def _localizar(self, chave: object) -> tuple[int, _No[T]]:
        for posicao, no in enumerate(self._nos()):
            if self._chave(no.item) == chave:
                return posicao, no
        raise KeyError(chave)

    @abstractmethod
    def _remover(self, posicao: int) -> T:
        """Desliga o nó; a posição já foi validada."""

    def inserir(self, posicao: int, item: T) -> None:
        self._validar_posicao(posicao, insercao=True)
        self._verificar_espaco()
        self._inserir(posicao, item)
        self._tamanho += 1
        self._busca = None

    def inserir_inicio(self, item: T) -> None:
        self.inserir(0, item)

    def inserir_fim(self, item: T) -> None:
        self.inserir(len(self), item)

    def inserir_antes(self, chave: object, item: T) -> None:
        posicao, _ = self._localizar(chave)
        self.inserir(posicao, item)

    def inserir_depois(self, chave: object, item: T) -> None:
        posicao, _ = self._localizar(chave)
        self.inserir(posicao + 1, item)

    def atualizar(self, posicao: int, item: T) -> None:
        self._validar_posicao(posicao)
        self._no(posicao).item = item
        self._busca = None

    def atualizar_chave(self, chave: object, item: T) -> None:
        _, no = self._localizar(chave)
        no.item = item
        self._busca = None

    def remover(self, posicao: int) -> T:
        self._validar_posicao(posicao)
        item = self._remover(posicao)
        self._tamanho -= 1
        self._busca = None
        return item

    def remover_inicio(self) -> T:
        return self.remover(0)

    def remover_fim(self) -> T:
        return self.remover(len(self) - 1)

    def remover_chave(self, chave: object) -> T:
        posicao, _ = self._localizar(chave)
        return self.remover(posicao)

    def consultar(self, posicao: int) -> T:
        self._validar_posicao(posicao)
        return self._no(posicao).item

    __getitem__ = consultar
    __setitem__ = atualizar

    def consultar_inicio(self) -> T:
        return self.consultar(0)

    def consultar_fim(self) -> T:
        return self.consultar(len(self) - 1)

    def consultar_chave(self, chave: object) -> T:
        self._busca = None
        _, no = self._localizar(chave)
        self._busca = (chave, no)
        return no.item

    def consultar_proximo(self, chave: object) -> T:
        if self._busca is not None and self._busca[0] == chave:
            no = self._busca[1]
            if no is not self._fim:
                for candidato in self._nos(no.proximo):
                    if self._chave(candidato.item) == chave:
                        self._busca = (chave, candidato)
                        return candidato.item
        raise KeyError(chave)

    def trocar(self, posicao: int) -> None:
        """Troca o item na posição dada com o item imediatamente seguinte."""
        self._validar_posicao(posicao)
        self._validar_posicao(posicao + 1)
        self._trocar_vizinhos(self._no(posicao))
        self._busca = None

    @staticmethod
    def _trocar_vizinhos(no: _No[T]) -> None:
        seguinte = no.proximo
        no.item, seguinte.item = seguinte.item, no.item

    def ordenar(self, *, reversa: bool = False) -> None:
        """Ordena pela chave, com borbulhamento estável em uma passagem por rodada."""
        self._busca = None
        for limite in range(len(self) - 1, 0, -1):
            trocou = False
            no = self._inicio
            for _ in range(limite):
                atual = self._chave(no.item)
                seguinte = self._chave(no.proximo.item)
                fora_da_ordem = atual < seguinte if reversa else seguinte < atual
                if fora_da_ordem:
                    self._trocar_vizinhos(no)
                    trocou = True
                no = no.proximo
            if not trocou:
                break

    def _inserir(self, posicao: int, item: T) -> None:
        no = self._tipo_no(item)
        self._encaixar(posicao, no, no)

    def _encaixar(self, posicao: int, inicio: _No[T], fim: _No[T]) -> None:
        if posicao == 0:
            fim.proximo = self._inicio
            self._inicio = inicio
        else:
            anterior = self._no(posicao - 1)
            fim.proximo = anterior.proximo
            anterior.proximo = inicio
        if posicao == len(self):
            self._fim = fim

    def inserir_lista(self, posicao: int, outra: "EstruturaLinear[T]") -> None:
        """Transfere os nós de outra para esta lista, esvaziando a origem."""
        self._validar_posicao(posicao, insercao=True)
        if (
            not isinstance(outra, EstruturaLinear)
            or self._tipo_no is not outra._tipo_no
        ):
            raise TypeError("As listas devem ter o mesmo tipo de encadeamento.")
        if outra is self:
            raise ValueError("Uma lista não pode ser inserida nela mesma.")
        quantidade = len(outra)
        self._verificar_espaco(quantidade)
        if quantidade == 0:
            return
        self._encaixar(posicao, outra._inicio, outra._fim)
        self._tamanho += quantidade
        self._busca = None
        outra._inicio = outra._fim = outra._busca = None
        outra._tamanho = 0

    def concatenar(self, outra: "EstruturaLinear[T]") -> None:
        self.inserir_lista(len(self), outra)

    def separar(self, posicao: int) -> "EstruturaLinear[T]":
        """Destaca a cauda a partir de posicao, inclusive."""
        self._validar_posicao(posicao, insercao=True)
        cauda = self._nova_lista()
        if posicao == len(self):
            return cauda
        cauda._fim = self._fim
        if posicao == 0:
            cauda._inicio = self._inicio
            self._inicio = self._fim = None
        else:
            anterior = self._no(posicao - 1)
            cauda._inicio = anterior.proximo
            anterior.proximo = None
            self._fim = anterior
        cauda._tamanho = len(self) - posicao
        self._tamanho = posicao
        self._busca = None
        self._ajustar_extremos()
        cauda._ajustar_extremos()
        return cauda

    def separar_chave(self, chave: object) -> "EstruturaLinear[T]":
        posicao, _ = self._localizar(chave)
        return self.separar(posicao)

    def _nova_lista(self) -> "EstruturaLinear[T]":
        return type(self)(chave=self._chave, capacidade=self._capacidade)

    def _ajustar_extremos(self) -> None:
        """Atualiza as ligações de fronteira, quando aplicável."""


class ListaEncadeadaSimples(EstruturaLinear[T]):
    def _remover(self, posicao: int) -> T:
        if posicao == 0:
            no = self._inicio
            self._inicio = no.proximo
            if no is self._fim:
                self._fim = None
        else:
            anterior = self._no(posicao - 1)
            no = anterior.proximo
            anterior.proximo = no.proximo
            if no is self._fim:
                self._fim = anterior
        return no.item


class ListaEncadeadaDupla(EstruturaLinear[T]):
    _tipo_no = _NoDuplo

    def __init__(
        self,
        itens: Iterable[T] = (),
        *,
        circular: bool = False,
        chave: Callable[[T], object] | None = None,
        capacidade: int | None = None,
    ):
        self._circular = circular
        super().__init__(itens, chave=chave, capacidade=capacidade)

    @property
    def circular(self) -> bool:
        return self._circular

    def _ajustar_extremos(self) -> None:
        if self._inicio is not None:
            self._inicio.anterior = self._fim if self.circular else None
            self._fim.proximo = self._inicio if self.circular else None

    def _no(self, posicao: int) -> _NoDuplo[T]:
        if posicao < len(self) // 2:
            return super()._no(posicao)
        no = self._fim
        for _ in range(len(self) - 1 - posicao):
            no = no.anterior
        return no

    def __reversed__(self) -> Iterator[T]:
        no = self._fim
        while no is not None:
            yield no.item
            if no is self._inicio:
                break
            no = no.anterior

    def _nova_lista(self) -> "ListaEncadeadaDupla[T]":
        return type(self)(
            circular=self.circular, chave=self._chave, capacidade=self._capacidade
        )

    def _encaixar(self, posicao: int, inicio: _NoDuplo[T], fim: _NoDuplo[T]) -> None:
        anterior = self._no(posicao - 1) if posicao else None
        seguinte = self._no(posicao) if posicao < len(self) else None
        if anterior is None:
            self._inicio = inicio
        else:
            anterior.proximo = inicio
        if seguinte is None:
            self._fim = fim
        else:
            seguinte.anterior = fim
        inicio.anterior = anterior
        fim.proximo = seguinte
        self._ajustar_extremos()

    def _remover(self, posicao: int) -> T:
        no = self._no(posicao)
        anterior = no.anterior if no is not self._inicio else None
        seguinte = no.proximo if no is not self._fim else None
        if anterior is None:
            self._inicio = seguinte
        else:
            anterior.proximo = seguinte
        if seguinte is None:
            self._fim = anterior
        else:
            seguinte.anterior = anterior
        self._ajustar_extremos()
        return no.item


class Fila(ListaEncadeadaSimples[T]):
    enfileirar = EstruturaLinear.inserir_fim
    desenfileirar = EstruturaLinear.remover_inicio
    frente = EstruturaLinear.consultar_inicio


class Deque(ListaEncadeadaDupla[T]):
    enfileirar = enfileirar_fim = EstruturaLinear.inserir_fim
    enfileirar_inicio = EstruturaLinear.inserir_inicio
    desenfileirar = desenfileirar_inicio = EstruturaLinear.remover_inicio
    desenfileirar_fim = EstruturaLinear.remover_fim
    frente = EstruturaLinear.consultar_inicio
    tras = EstruturaLinear.consultar_fim
