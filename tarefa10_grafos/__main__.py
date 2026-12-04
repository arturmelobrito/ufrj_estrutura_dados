"""Interface de terminal para as demonstrações e a comparação de armazenamento."""

import argparse
import csv
from dataclasses import astuple, fields
from pathlib import Path
import sys

from .algoritmos import bfs, caminho_largura, dfs, dijkstra
from .benchmark import Medida, medir
from .diagramas import salvar_svg
from .exemplos import automato, mer, rede, ruas, validar_numero
from .grafos import REPRESENTACOES


def _consulta(parser: argparse.ArgumentParser, titulo: str) -> None:
    parser.add_argument("--origem", help="chave de origem da consulta")
    parser.add_argument("--destino", help="chave do destino da consulta")
    parser.add_argument(
        "--svg", type=Path, metavar="ARQUIVO", help=f"salva {titulo} em SVG"
    )


def _demonstrar(args) -> None:
    if args.comando == "mer":
        grafo = mer(args.armazenamento)
        for aresta in grafo.arestas:
            print(
                f"{aresta.rotulo} ({len(aresta.extremidades)}): {', '.join(aresta.extremidades)}"
            )
        print(
            salvar_svg(
                grafo,
                args.svg,
                titulo="Modelo entidade-relacionamento",
                entidade_relacao=True,
            )
        )
        return
    grafo = (
        rede(args.armazenamento) if args.comando == "rede" else ruas(args.armazenamento)
    )
    titulo = "Rede de amizades" if args.comando == "rede" else "Mapa de ruas"
    origem = (
        args.origem
        if args.origem is not None
        else ("Ana" if args.comando == "rede" else "A")
    )
    print("BFS:", " → ".join(bfs(grafo, origem)))
    print("DFS:", " → ".join(dfs(grafo, origem)))
    if args.destino is not None:
        if args.comando == "rede":
            caminho = caminho_largura(grafo, origem, args.destino)
            print("Apresentações:", " → ".join(caminho) if caminho else "sem ligação")
        else:
            caminho = dijkstra(grafo, origem, args.destino)
            if caminho is None:
                print("Rota: sem ligação")
            else:
                custo, vertices = caminho
                print(f"Rota: {' → '.join(vertices)} ({custo:g} m)")
    if args.svg:
        print(salvar_svg(grafo, args.svg, titulo=titulo))


def main() -> None:
    parser = argparse.ArgumentParser(description="Tarefa 10 — Grafos.")
    parser.add_argument(
        "--armazenamento", choices=tuple(REPRESENTACOES), default="adjacencia"
    )
    sub = parser.add_subparsers(dest="comando", required=True)
    _consulta(sub.add_parser("rede", help="rede de amizades"), "a rede")
    _consulta(sub.add_parser("ruas", help="mapa de ruas de mão única"), "o mapa")
    sub_mer = sub.add_parser("mer", help="diagrama entidade-relacionamento")
    sub_mer.add_argument("--svg", type=Path, default=Path("mer.svg"), metavar="ARQUIVO")
    sub_validar = sub.add_parser("automato", help="reconhece números com expoente")
    sub_validar.add_argument("textos", nargs="+")
    sub_medida = sub.add_parser(
        "benchmark", help="compara as quatro representações em CSV"
    )
    sub_medida.add_argument("--vertices", type=int, default=120)
    sub_medida.add_argument("--repeticoes", type=int, default=9)
    sub_medida.add_argument("--semente", type=int, default=10)

    args = parser.parse_args()
    try:
        if args.comando == "automato":
            grafo = automato(args.armazenamento)
            for valor in args.textos:
                estado = "aceito" if validar_numero(valor, grafo) else "rejeitado"
                print(f"{valor!r}: {estado}")
        elif args.comando == "benchmark":
            medidas = medir(args.vertices, args.repeticoes, args.semente)
            escritor = csv.writer(sys.stdout, lineterminator="\n")
            escritor.writerow(campo.name for campo in fields(Medida))
            escritor.writerows(astuple(medida) for medida in medidas)
        else:
            _demonstrar(args)
    except (KeyError, ValueError, OSError) as erro:
        parser.exit(2, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
