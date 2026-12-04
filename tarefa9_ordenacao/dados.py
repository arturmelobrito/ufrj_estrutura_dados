"""Geração determinística de CSV sintético para experimentar buffers pequenos."""

import csv
from math import gcd
from pathlib import Path


def gerar_csv(arquivo: str | Path, quantidade: int) -> None:
    if type(quantidade) is not int or quantidade < 1:
        raise ValueError("A quantidade deve ser um número inteiro positivo.")
    destino = Path(arquivo)
    cidades = ("Rio de Janeiro", "Niterói", "Volta Redonda", "Petrópolis")
    # A progressão modular percorre todos os IDs uma vez sem armazenar a permutação.
    passo = max(1, quantidade // 2)
    while gcd(passo, quantidade) != 1:
        passo += 1
    deslocamento = quantidade // 3
    escrita = destino.open("x", encoding="utf-8", newline="")
    try:
        with escrita:
            escritor = csv.writer(escrita)
            escritor.writerow(("id", "nome", "cidade"))
            for i in range(quantidade):
                codigo = (passo * i + deslocamento) % quantidade + 1
                escritor.writerow(
                    (codigo, f"Pessoa {codigo:09d}", cidades[codigo % len(cidades)])
                )
    except BaseException:
        destino.unlink()
        raise
