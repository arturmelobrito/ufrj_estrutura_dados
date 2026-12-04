"""Interface de terminal para ordenar e gerar CSV."""

import argparse
from pathlib import Path

from .dados import gerar_csv
from .ordenacao import BUFFER_PADRAO, ordenar_csv


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tarefa 09 — Ordenação externa de CSV."
    )
    comandos = parser.add_subparsers(dest="comando", required=True)
    gerar = comandos.add_parser("gerar", help="gera um CSV sintético com IDs únicos")
    gerar.add_argument("saida", type=Path, help="novo arquivo CSV")
    gerar.add_argument(
        "--linhas", type=int, default=20_000, help="quantidade de registros"
    )

    ordenar = comandos.add_parser("ordenar", help="ordena um CSV UTF-8 com cabeçalho")
    ordenar.add_argument("entrada", type=Path)
    ordenar.add_argument("saida", type=Path)
    coluna = ordenar.add_mutually_exclusive_group(required=True)
    coluna.add_argument("--coluna", help="nome da coluna-chave no cabeçalho")
    coluna.add_argument(
        "--indice", type=int, help="posição da coluna, começando em zero"
    )
    ordenar.add_argument("--ordem", choices=("asc", "desc"), default="asc")
    ordenar.add_argument(
        "--tipo", choices=("texto", "inteiro", "decimal"), default="texto"
    )
    ordenar.add_argument(
        "--buffer-bytes",
        type=int,
        default=BUFFER_PADRAO,
        help="limite estimado do lote em bytes (padrão: %(default)s)",
    )
    ordenar.add_argument(
        "--delimitador", default=",", help="separador de coluna (padrão: vírgula)"
    )

    args = parser.parse_args()
    try:
        if args.comando == "gerar":
            gerar_csv(args.saida, args.linhas)
            print(f"{args.linhas} registros gravados em {args.saida}.")
            return

        estatisticas = ordenar_csv(
            args.entrada,
            args.saida,
            args.coluna if args.coluna is not None else args.indice,
            ordem=args.ordem,
            tipo=args.tipo,
            buffer_bytes=args.buffer_bytes,
            delimitador=args.delimitador,
        )
        print(f"Registros: {estatisticas.registros}")
        print(f"Runs iniciais: {estatisticas.runs_iniciais}")
        print(f"Intercalações: {estatisticas.intercalacoes}")
        print(f"Maior run inicial: {estatisticas.maior_run_registros} registros")
        print(f"Pico estimado do lote: {estatisticas.pico_buffer_estimado_bytes} bytes")
        print(f"Saída: {args.saida}")
    except (OSError, ValueError) as erro:
        parser.exit(2, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
