"""Índice invertido com uma lista de palavras e listas de ocorrências."""

from dataclasses import dataclass, field
from itertools import groupby
from pathlib import Path
import unicodedata

from .estruturas import ListaEncadeadaSimples


@dataclass(frozen=True, slots=True)
class Posicao:
    linha: int
    palavra: int


@dataclass(slots=True)
class Entrada:
    palavra: str
    ocorrencias: ListaEncadeadaSimples[Posicao] = field(
        default_factory=ListaEncadeadaSimples
    )


def normalizar(texto: str) -> str:
    return unicodedata.normalize("NFC", texto.casefold())


def _caractere_de_palavra(caractere: str) -> bool:
    return caractere.isalnum() or unicodedata.category(caractere).startswith("M")


def _palavras(texto: str):
    for eh_palavra, grupo in groupby(texto, key=_caractere_de_palavra):
        if eh_palavra:
            termo = "".join(grupo)
            if any(caractere.isalnum() for caractere in termo):
                yield normalizar(termo)


class IndiceInvertido:
    def __init__(self):
        self._palavras = ListaEncadeadaSimples(chave=lambda entrada: entrada.palavra)

    @classmethod
    def de_arquivo(cls, caminho: str | Path) -> "IndiceInvertido":
        indice = cls()
        with open(caminho, encoding="utf-8-sig") as arquivo:
            # O mapa é temporário e evita percorrer a lista a cada palavra lida.
            entradas: dict[str, Entrada] = {}
            for linha, texto in enumerate(arquivo, 1):
                for coluna, palavra in enumerate(_palavras(texto), 1):
                    entrada = entradas.get(palavra)
                    if entrada is None:
                        entrada = entradas[palavra] = Entrada(palavra)
                        indice._palavras.inserir_fim(entrada)
                    entrada.ocorrencias.inserir_fim(Posicao(linha, coluna))
        return indice

    def buscar(self, palavra: str) -> tuple[Posicao, ...]:
        try:
            entrada = self._palavras.consultar_chave(normalizar(palavra))
        except KeyError:
            return ()
        return tuple(entrada.ocorrencias)
