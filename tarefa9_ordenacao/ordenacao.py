"""Geração de runs em memória e fusão externa estável de arquivos CSV."""

from collections.abc import Callable, Iterator
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from operator import itemgetter
from pathlib import Path
from struct import calcsize
from sys import getsizeof
from tempfile import TemporaryDirectory

BUFFER_PADRAO = 8 * 1024**2
_CUSTO_LISTA_VAZIA = getsizeof([])
# Reserva estimada para referências da lista, chaves e área auxiliar da ordenação.
_CUSTO_REFERENCIAS = 4 * calcsize("P")
Chave = str | int | Decimal
Registro = tuple[Chave, list[str]]


@dataclass(frozen=True, slots=True)
class EstatisticasOrdenacao:
    registros: int
    runs_iniciais: int
    intercalacoes: int
    maior_run_registros: int
    pico_buffer_estimado_bytes: int


def _decimal(valor: str) -> Decimal:
    try:
        numero = Decimal(valor)
    except InvalidOperation as erro:
        raise ValueError("valor decimal inválido") from erro
    if not numero.is_finite():
        raise ValueError("valor decimal deve ser finito")
    return numero


_CONVERSORES: dict[str, Callable[[str], Chave]] = {
    "texto": str,
    "inteiro": int,
    "decimal": _decimal,
}


def _indice_coluna(cabecalho: list[str], coluna: str | int) -> int:
    if type(coluna) is int and 0 <= coluna < len(cabecalho):
        return coluna
    if isinstance(coluna, str) and cabecalho.count(coluna) == 1:
        return cabecalho.index(coluna)
    if isinstance(coluna, str) and coluna in cabecalho:
        raise ValueError(f"A coluna {coluna!r} é ambígua. Informe sua posição.")
    raise ValueError(f"Coluna inexistente no cabeçalho: {coluna!r}.")


def _registros(
    leitor, arquivo: Path, colunas: int, indice: int, converter: Callable[[str], Chave]
) -> Iterator[Registro]:
    try:
        for linha in leitor:
            if len(linha) != colunas:
                raise ValueError(
                    f"{arquivo}: linha {leitor.line_num}: esperadas {colunas} colunas, "
                    f"encontradas {len(linha)}."
                )
            valor = linha[indice]
            if not valor.strip():
                raise ValueError(f"{arquivo}: linha {leitor.line_num}: chave vazia.")
            try:
                chave = converter(valor)
            except ValueError as erro:
                raise ValueError(
                    f"{arquivo}: linha {leitor.line_num}: chave inválida {valor!r}."
                ) from erro
            yield chave, linha
    except csv.Error as erro:
        raise ValueError(
            f"{arquivo}: linha {leitor.line_num}: CSV inválido: {erro}."
        ) from erro


def _custo(registro: Registro, indice: int) -> int:
    chave, linha = registro
    custo_chave = 0 if chave is linha[indice] else getsizeof(chave)
    return (
        _CUSTO_REFERENCIAS
        + getsizeof(registro)
        + getsizeof(linha)
        + sum(getsizeof(campo) for campo in linha)
        + custo_chave
    )


def _gravar_run(
    arquivo: Path,
    cabecalho: list[str],
    lote: list[Registro],
    delimitador: str,
    descendente: bool,
) -> None:
    lote.sort(key=itemgetter(0), reverse=descendente)
    with arquivo.open("w", encoding="utf-8", newline="") as escrita:
        escritor = csv.writer(escrita, delimiter=delimitador)
        escritor.writerow(cabecalho)
        escritor.writerows(linha for _, linha in lote)


def _dividir_em_runs(
    registros: Iterator[Registro],
    pasta: Path,
    cabecalho: list[str],
    indice: int,
    buffer_bytes: int,
    delimitador: str,
    descendente: bool,
) -> EstatisticasOrdenacao:
    lote = []
    bytes_usados = _CUSTO_LISTA_VAZIA
    pico_bytes = maior_run = total = quantidade = 0
    for registro in registros:
        custo = _custo(registro, indice)
        if _CUSTO_LISTA_VAZIA + custo > buffer_bytes:
            raise ValueError(
                f"O registro {total + 1} supera o buffer estimado de {buffer_bytes} "
                f"bytes. Use um buffer de pelo menos {_CUSTO_LISTA_VAZIA + custo} bytes."
            )
        if bytes_usados + custo > buffer_bytes:
            _gravar_run(
                pasta / f"run_{quantidade}.csv",
                cabecalho,
                lote,
                delimitador,
                descendente,
            )
            quantidade += 1
            lote.clear()
            bytes_usados = _CUSTO_LISTA_VAZIA
        lote.append(registro)
        bytes_usados += custo
        pico_bytes = max(pico_bytes, bytes_usados)
        maior_run = max(maior_run, len(lote))
        total += 1
    if lote or quantidade == 0:
        _gravar_run(
            pasta / f"run_{quantidade}.csv", cabecalho, lote, delimitador, descendente
        )
        if lote:
            quantidade += 1
    return EstatisticasOrdenacao(
        total, quantidade, max(0, quantidade - 1), maior_run, pico_bytes
    )


def _intercalar(
    arquivo_a: Path,
    arquivo_b: Path,
    destino: Path,
    indice: int,
    converter: Callable[[str], Chave],
    delimitador: str,
    descendente: bool,
) -> None:
    with (
        arquivo_a.open(encoding="utf-8", newline="") as entrada_a,
        arquivo_b.open(encoding="utf-8", newline="") as entrada_b,
        destino.open("w", encoding="utf-8", newline="") as saida,
    ):
        leitor_a = csv.reader(entrada_a, delimiter=delimitador, strict=True)
        leitor_b = csv.reader(entrada_b, delimiter=delimitador, strict=True)
        escritor = csv.writer(saida, delimiter=delimitador)
        cabecalho = next(leitor_a)
        next(leitor_b)
        escritor.writerow(cabecalho)
        a = _registros(leitor_a, arquivo_a, len(cabecalho), indice, converter)
        b = _registros(leitor_b, arquivo_b, len(cabecalho), indice, converter)
        item_a, item_b = next(a, None), next(b, None)
        while item_a is not None and item_b is not None:
            chave_a, linha_a = item_a
            chave_b, linha_b = item_b
            # O run esquerdo sempre contém os registros mais antigos nos empates.
            esquerda_primeiro = (
                chave_a >= chave_b if descendente else chave_a <= chave_b
            )
            if esquerda_primeiro:
                escritor.writerow(linha_a)
                item_a = next(a, None)
            else:
                escritor.writerow(linha_b)
                item_b = next(b, None)
        for atual, restantes in ((item_a, a), (item_b, b)):
            if atual is not None:
                escritor.writerow(atual[1])
                escritor.writerows(linha for _, linha in restantes)


def _fundir_runs(
    pasta: Path,
    inicio: int,
    fim: int,
    indice: int,
    converter: Callable[[str], Chave],
    delimitador: str,
    descendente: bool,
) -> Path:
    if fim - inicio <= 1:
        return pasta / f"run_{inicio}.csv"
    meio = (inicio + fim) // 2
    opcoes = (indice, converter, delimitador, descendente)
    arquivo_a = _fundir_runs(pasta, inicio, meio, *opcoes)
    arquivo_b = _fundir_runs(pasta, meio, fim, *opcoes)
    destino = pasta / f"merge_{inicio}_{fim}.csv"
    _intercalar(arquivo_a, arquivo_b, destino, *opcoes)
    arquivo_a.unlink()
    arquivo_b.unlink()
    return destino


def ordenar_csv(
    entrada: str | Path,
    saida: str | Path,
    coluna: str | int,
    *,
    ordem: str = "asc",
    tipo: str = "texto",
    buffer_bytes: int = BUFFER_PADRAO,
    delimitador: str = ",",
) -> EstatisticasOrdenacao:
    """Ordena um CSV UTF-8 com cabeçalho. A posição da coluna começa em zero."""
    if ordem not in {"asc", "desc"}:
        raise ValueError("A ordem deve ser asc ou desc.")
    if tipo not in _CONVERSORES:
        raise ValueError("O tipo deve ser texto, inteiro ou decimal.")
    if type(buffer_bytes) is not int or buffer_bytes <= 0:
        raise ValueError("O buffer deve ser um número inteiro positivo de bytes.")
    if len(delimitador) != 1 or delimitador in '\r\n"\0':
        raise ValueError(
            "Informe um delimitador de um caractere diferente de aspas ou quebra de linha."
        )
    origem, destino = Path(entrada), Path(saida)
    converter = _CONVERSORES[tipo]
    descendente = ordem == "desc"
    with TemporaryDirectory(prefix=".mergesort-", dir=destino.parent) as temporario:
        pasta = Path(temporario)
        with origem.open(encoding="utf-8-sig", newline="") as arquivo:
            leitor = csv.reader(arquivo, delimiter=delimitador, strict=True)
            try:
                cabecalho = next(leitor, None)
            except csv.Error as erro:
                raise ValueError(f"{origem}: cabeçalho CSV inválido: {erro}.") from erro
            if not cabecalho:
                raise ValueError(f"{origem}: informe um CSV com cabeçalho.")
            indice = _indice_coluna(cabecalho, coluna)
            registros = _registros(leitor, origem, len(cabecalho), indice, converter)
            estatisticas = _dividir_em_runs(
                registros,
                pasta,
                cabecalho,
                indice,
                buffer_bytes,
                delimitador,
                descendente,
            )
        ordenado = _fundir_runs(
            pasta,
            0,
            estatisticas.runs_iniciais,
            indice,
            converter,
            delimitador,
            descendente,
        )
        ordenado.replace(destino)
    return estatisticas
