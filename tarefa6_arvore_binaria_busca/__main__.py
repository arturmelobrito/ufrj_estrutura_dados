"""Terminal para consultar e manter o arquivo indexado."""

import argparse
import cmd
import csv
import shlex
import sys

from .arquivo import ArquivoIndexado
from .registros import Registro


def _argumentos(texto: str) -> list[str]:
    if sys.platform != "win32":
        return shlex.split(texto)
    leitor = shlex.shlex(texto, posix=True)
    leitor.commenters = leitor.escape = ""
    leitor.whitespace_split = True
    return list(leitor)


class Console(cmd.Cmd):
    intro = "Arquivo indexado. Use help para listar os comandos."
    prompt = "índice> "

    def __init__(self, base: ArquivoIndexado):
        super().__init__()
        self.base = base

    def emptyline(self):
        pass

    def onecmd(self, linha):
        try:
            return super().onecmd(linha)
        except (OSError, ValueError, KeyError, RuntimeError, csv.Error) as erro:
            print(f"Erro: {erro}", file=self.stdout)
            return False

    def do_inserir(self, texto):
        """inserir CPF AAAA-MM-DD "NOME" """
        args = _argumentos(texto)
        if len(args) < 3:
            raise ValueError("Use inserir CPF AAAA-MM-DD NOME.")
        cpf, nascimento, *nome = args
        posicao = self.base.inserir(Registro.de_campos(cpf, " ".join(nome), nascimento))
        print(f"Registro inserido na linha {posicao}.", file=self.stdout)

    def do_buscar(self, texto):
        """buscar CAMPO VALOR"""
        args = _argumentos(texto)
        if len(args) < 2:
            raise ValueError("Use buscar CAMPO VALOR.")
        campo, *valor = args
        quantidade = 0
        for posicao, registro in self.base.buscar(campo, " ".join(valor)):
            print(f"Linha {posicao} | {' | '.join(registro.campos)}", file=self.stdout)
            quantidade += 1
        if quantidade == 0:
            print("Nenhum registro encontrado.", file=self.stdout)

    def do_remover(self, texto):
        """remover CPF"""
        try:
            registro = self.base.remover(texto.strip())
        except KeyError:
            print("Nenhum registro encontrado.", file=self.stdout)
        else:
            print(f"Registro removido: {registro.cpf}.", file=self.stdout)

    def do_indexar(self, texto):
        """indexar cpf|nome|nascimento"""
        self.base.criar_indice(texto.strip())
        self.do_indices("")

    def do_indices(self, _):
        """Lista os campos indexados."""
        print(", ".join(self.base.campos_indexados), file=self.stdout)

    def do_reindexar(self, _):
        """Reconstrói e compacta o diário dos índices."""
        self.base.reindexar()
        print("Índices reconstruídos.", file=self.stdout)

    def do_importar(self, texto):
        """importar ARQUIVO.csv"""
        args = _argumentos(texto)
        if len(args) != 1:
            raise ValueError("Use importar ARQUIVO.csv.")
        print(
            f"Registros importados: {self.base.importar_csv(args[0])}.",
            file=self.stdout,
        )

    def do_exportar(self, texto):
        """exportar CAMPO ARQUIVO.csv"""
        args = _argumentos(texto)
        if len(args) != 2:
            raise ValueError("Use exportar CAMPO ARQUIVO.csv.")
        print(
            f"Registros exportados: {self.base.exportar_csv(*args)}.", file=self.stdout
        )

    def do_sair(self, _):
        """Fecha o arquivo e encerra a sessão."""
        return True

    def do_EOF(self, _):
        return self.do_sair("")


def main():
    parser = argparse.ArgumentParser(
        description="Tarefa 06 — Índice de registros em ABB."
    )
    parser.add_argument(
        "arquivo", help="arquivo TXT de registros, criado se ainda não existir"
    )
    args = parser.parse_args()
    try:
        with ArquivoIndexado(args.arquivo) as base:
            Console(base).cmdloop()
    except (OSError, ValueError) as erro:
        parser.exit(2, f"Erro: {erro}\n")
    except KeyboardInterrupt:
        print()
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
