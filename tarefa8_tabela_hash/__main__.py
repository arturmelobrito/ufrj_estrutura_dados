"""Terminal para deduplicar CSV e comparar funções de dispersão."""

import argparse
import csv
from pathlib import Path

from .deduplicacao import deduplicar_csv
from .dispersao import FUNCOES
from .tabela import METODOS


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Tarefa 08 — Tabela hash e deduplicação de CSV."
    )
    subcomandos = parser.add_subparsers(dest="comando", required=True)
    deduplicar = subcomandos.add_parser(
        "deduplicar", help="grava um CSV sem duplicatas"
    )
    comparar = subcomandos.add_parser(
        "comparar", help="mede colisões sobre o mesmo CSV"
    )
    for comando in (deduplicar, comparar):
        comando.add_argument("entrada", type=Path)
        comando.add_argument("--chave", default="cpf", metavar="CAMPO")
        comando.add_argument("--capacidade", type=int, default=32)
    deduplicar.add_argument("saida", type=Path)
    deduplicar.add_argument("--hash", choices=FUNCOES, default="universal")
    deduplicar.add_argument("--metodo", choices=METODOS, default="aberto")

    args = parser.parse_args()
    opcoes = dict(campo=args.chave, capacidade=args.capacidade)
    try:
        if args.comando == "deduplicar":
            resumo = deduplicar_csv(
                args.entrada,
                args.saida,
                funcao=FUNCOES[args.hash],
                metodo=args.metodo,
                **opcoes,
            )
            print(
                f"Linhas lidas: {resumo.lidas} | Únicas: {resumo.unicas} | "
                f"Duplicatas: {resumo.duplicatas} | Colisões: {resumo.colisoes}"
            )
        else:
            print(
                f"{'Método':<12} {'Função':<16} {'Lidas':>7} {'Únicas':>7} "
                f"{'Duplicatas':>11} {'Colisões':>9} {'Capacidade':>11} {'Reorgs.':>8}"
            )
            for metodo in METODOS:
                for nome, funcao in FUNCOES.items():
                    resumo = deduplicar_csv(
                        args.entrada, funcao=funcao, metodo=metodo, **opcoes
                    )
                    print(
                        f"{metodo:<12} {nome:<16} {resumo.lidas:>7} {resumo.unicas:>7} "
                        f"{resumo.duplicatas:>11} {resumo.colisoes:>9} "
                        f"{resumo.capacidade:>11} {resumo.redimensionamentos:>8}"
                    )
    except (OSError, ValueError, csv.Error) as erro:
        parser.exit(2, f"Erro: {erro}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
