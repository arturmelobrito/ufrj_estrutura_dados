"""Funções de dispersão para chaves inteiras."""

from collections.abc import Callable
from math import isqrt
from random import Random

FuncaoHash = Callable[[int, int], int]


def divisao(chave: int, capacidade: int) -> int:
    return chave % capacidade


def dobra(chave: int, capacidade: int) -> int:
    restante = abs(chave)
    soma = 0
    while restante:
        restante, parte = divmod(restante, 1000)
        soma += parte
    return soma % capacidade


def multiplicacao(chave: int, capacidade: int) -> int:
    # Aproxima a constante multiplicativa da razão áurea com 64 bits.
    fracao = (chave * 11400714819323198485) % (1 << 64)
    return (fracao * capacidade) >> 64


def meio_quadrado(chave: int, capacidade: int) -> int:
    quadrado = str(chave * chave)
    largura = min(len(str(capacidade - 1)), len(quadrado))
    inicio = (len(quadrado) - largura) // 2
    return int(quadrado[inicio : inicio + largura]) % capacidade


def extracao(chave: int, capacidade: int) -> int:
    return (abs(chave) // 100 % 100_000) % capacidade


def raiz(chave: int, capacidade: int) -> int:
    return isqrt(abs(chave)) % capacidade


def universal(semente: int = 8) -> FuncaoHash:
    """Sorteia a e b para h(k) = ((a k + b) mod p) mod m."""
    gerador = Random(semente)
    primo = (1 << 61) - 1
    a = gerador.randrange(1, primo)
    b = gerador.randrange(primo)

    def calcular(chave: int, capacidade: int) -> int:
        return ((a * chave + b) % primo) % capacidade

    return calcular


UNIVERSAL = universal()

FUNCOES: dict[str, FuncaoHash] = {
    "divisao": divisao,
    "dobra": dobra,
    "multiplicacao": multiplicacao,
    "meio_quadrado": meio_quadrado,
    "extracao": extracao,
    "raiz": raiz,
    "universal": UNIVERSAL,
}
