"""Deduplicação estável de CSV por uma chave inteira."""

import csv
from dataclasses import dataclass
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from typing import TextIO

from .dispersao import UNIVERSAL, FuncaoHash
from .tabela import TabelaHash

_CPF = re.compile(r"(?:[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2})")
_INTEIRO = re.compile(r"[+-]?[0-9]+")


@dataclass(frozen=True, slots=True)
class Resumo:
    lidas: int
    unicas: int
    duplicatas: int
    colisoes: int
    capacidade: int
    redimensionamentos: int


def _chave_inteira(valor: str, campo: str) -> int:
    limpo = valor.strip()
    if campo.casefold() == "cpf":
        if _CPF.fullmatch(limpo) is None:
            raise ValueError("CPF deve ter 11 dígitos, com ou sem pontuação.")
        return int(limpo.replace(".", "").replace("-", ""))
    if _INTEIRO.fullmatch(limpo) is None:
        raise ValueError(f"O campo {campo!r} deve conter uma chave inteira.")
    return int(limpo)


def _processar(
    fonte: TextIO,
    saida: TextIO | None,
    campo: str,
    tabela: TabelaHash[tuple[str, ...]],
) -> Resumo:
    leitor = csv.reader(fonte, strict=True)
    escritor = csv.writer(saida) if saida is not None else None
    cabecalho = next(leitor, None)
    if not cabecalho or any(not nome for nome in cabecalho):
        raise ValueError("O CSV precisa de um cabeçalho com os nomes dos campos.")
    if len(set(cabecalho)) != len(cabecalho):
        raise ValueError("O CSV tem nomes de campos repetidos no cabeçalho.")
    if campo not in cabecalho:
        raise ValueError(f"Campo {campo!r} ausente no cabeçalho do CSV.")
    indice = cabecalho.index(campo)
    if escritor is not None:
        escritor.writerow(cabecalho)

    total = 0
    for linha in leitor:
        total += 1
        if len(linha) != len(cabecalho):
            raise ValueError(f"Linha {leitor.line_num}: número de colunas inválido.")
        try:
            chave = _chave_inteira(linha[indice], campo)
        except ValueError as erro:
            raise ValueError(f"Linha {leitor.line_num}: {erro}") from erro
        nova = tabela.inserir(chave, tuple(linha))
        if nova and escritor is not None:
            escritor.writerow(linha)

    return Resumo(
        lidas=total,
        unicas=len(tabela),
        duplicatas=total - len(tabela),
        colisoes=tabela.colisoes,
        capacidade=tabela.capacidade,
        redimensionamentos=tabela.redimensionamentos,
    )


def deduplicar_csv(
    entrada: str | Path,
    saida: str | Path | None = None,
    *,
    campo: str = "cpf",
    funcao: FuncaoHash = UNIVERSAL,
    metodo: str = "aberto",
    capacidade: int = 32,
) -> Resumo:
    """Mantém a primeira ocorrência de cada chave e retorna as métricas."""
    origem = Path(entrada).resolve()
    tabela: TabelaHash[tuple[str, ...]] = TabelaHash(
        capacidade, funcao=funcao, metodo=metodo
    )
    with origem.open(encoding="utf-8-sig", newline="") as fonte:
        if saida is None:
            return _processar(fonte, None, campo, tabela)
        destino = Path(saida).resolve()
        if origem == destino or (destino.exists() and origem.samefile(destino)):
            raise ValueError("Use um arquivo de saída diferente do arquivo de entrada.")
        temporario = NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=destino.parent,
            delete=False,
        )
        caminho = Path(temporario.name)
        try:
            with temporario:
                resumo = _processar(fonte, temporario, campo, tabela)
            # Uma entrada inválida não altera um CSV de saída já existente.
            caminho.replace(destino)
            return resumo
        finally:
            caminho.unlink(missing_ok=True)
