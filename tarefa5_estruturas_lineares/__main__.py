"""Interfaces de terminal para as três aplicações da tarefa."""

import argparse
import cmd
import csv
from datetime import datetime
from time import sleep
import shlex
import sys

from .bandejao import Bandejao, Contagem
from .geometria import EditorFiguras
from .indice import IndiceInvertido
from .visualizacao import abrir_svg


def ler_argumentos(linha: str) -> list[str]:
    if sys.platform != "win32":
        return shlex.split(linha)
    argumentos = shlex.shlex(linha, posix=True)
    argumentos.whitespace_split = True
    argumentos.commenters = ""
    argumentos.escape = ""
    return list(argumentos)


def pontos(texto):
    return [tuple(map(float, par.split(","))) for par in texto.split()]


def limites(inicio="0", fim=None):
    return int(inicio), int(fim) if fim is not None else None


class Console(cmd.Cmd):
    def emptyline(self):
        pass

    def onecmd(self, linha):
        try:
            return super().onecmd(linha)
        except (
            ValueError,
            IndexError,
            KeyError,
            OverflowError,
            OSError,
            csv.Error,
        ) as erro:
            print(f"Erro: {erro}", file=self.stdout)
            return False

    def do_sair(self, _):
        """Encerra a sessão."""
        return True

    def do_EOF(self, _):
        return True


class ConsoleEditor(Console):
    intro = "Editor de figuras. Use help para listar os comandos."
    prompt = "figuras> "

    def __init__(self):
        super().__init__()
        self.editor = EditorFiguras()

    def do_criar(self, linha):
        """criar NOME aberta|fechada X,Y X,Y ..."""
        nome, tipo, *vertices = ler_argumentos(linha)
        if tipo not in {"aberta", "fechada"}:
            raise ValueError("Escolha aberta ou fechada.")
        self.editor.criar(nome, pontos(" ".join(vertices)), fechada=tipo == "fechada")

    def do_listar(self, _):
        """Lista as figuras abertas no editor."""
        for nome in self.editor.nomes():
            print(nome, file=self.stdout)

    def do_vertices(self, linha):
        """vertices NOME"""
        (nome,) = ler_argumentos(linha)
        for i, ponto in enumerate(self.editor.obter(nome)):
            print(i, *ponto, file=self.stdout)

    def do_remover(self, linha):
        """remover NOME"""
        (nome,) = ler_argumentos(linha)
        self.editor.remover(nome)

    def do_importar(self, linha):
        """importar ARQUIVO [NOME]"""
        args = ler_argumentos(linha)
        if len(args) not in {1, 2}:
            raise ValueError("Informe o arquivo e, opcionalmente, o nome da figura.")
        print(*self.editor.importar_csv(*args), file=self.stdout)

    def do_perimetro(self, linha):
        """perimetro NOME"""
        (nome,) = ler_argumentos(linha)
        print(f"{self.editor.obter(nome).perimetro():g}", file=self.stdout)

    def do_editar(self, linha):
        """editar NOME INICIO FIM X,Y ... (FIM é exclusivo)"""
        nome, inicio, fim, *vertices = ler_argumentos(linha)
        self.editor.obter(nome).substituir(
            pontos(" ".join(vertices)), *limites(inicio, fim)
        )

    def do_transladar(self, linha):
        """transladar NOME DX DY [INICIO [FIM]]"""
        nome, dx, dy, *trecho = ler_argumentos(linha)
        self.editor.obter(nome).transladar(
            (float(dx), float(dy)), *self._trecho(trecho)
        )

    def do_escalar(self, linha):
        """escalar NOME FATOR [INICIO [FIM]]"""
        nome, fator, *trecho = ler_argumentos(linha)
        self.editor.obter(nome).escalar(float(fator), *self._trecho(trecho))

    @staticmethod
    def _trecho(trecho):
        if len(trecho) > 2:
            raise ValueError("O intervalo usa até dois índices.")
        return limites(*trecho)

    def do_concatenar(self, linha):
        """concatenar NOVA PRIMEIRA LADO SEGUNDA LADO"""
        nova, primeira, lado, segunda, outro = ler_argumentos(linha)
        self.editor.concatenar(nova, primeira, int(lado), segunda, int(outro))

    def do_sweep(self, linha):
        """sweep NOME LADO X,Y X,Y ..."""
        nome, lado, *trajetoria = ler_argumentos(linha)
        self.editor.obter(nome).sweep(int(lado), pontos(" ".join(trajetoria)))

    def do_desenhar(self, linha):
        """desenhar ARQUIVO.svg [NOME ...] [--origem] [--abrir]"""
        args = ler_argumentos(linha)
        abrir = "--abrir" in args
        if abrir:
            args.remove("--abrir")
        origem = "--origem" in args
        if origem:
            args.remove("--origem")
        if not args:
            raise ValueError(
                "Informe o arquivo SVG e, opcionalmente, os nomes das figuras."
            )
        destino = self.editor.desenhar(*args, origem=origem)
        print(destino, file=self.stdout)
        if abrir and not abrir_svg(destino):
            print(
                "SVG salvo. Abra o caminho acima no navegador para visualizar.",
                file=self.stdout,
            )


def formatar(contagem: Contagem) -> str:
    return (
        f"posição {contagem.posicao} | {contagem.minutos_restantes:.2f} min restantes"
        f" | agora {contagem.agora:%d/%m %H:%M:%S}"
        f" | retirada {contagem.retirada:%d/%m %H:%M:%S}"
    )


class ConsoleBandejao(Console):
    intro = "Fila do bandejão. Use help para listar os comandos."
    prompt = "bandejão> "

    def __init__(self, bandejao):
        super().__init__()
        self.bandejao = bandejao

    def do_estimar(self, _):
        """Mostra a previsão para um novo pedido."""
        print(formatar(self.bandejao.estimativa()), file=self.stdout)

    def do_entrar(self, usuario):
        """entrar USUÁRIO"""
        print(formatar(self.bandejao.entrar(usuario)), file=self.stdout)

    def do_contagem(self, usuario):
        """contagem USUÁRIO"""
        print(formatar(self.bandejao.contagem(usuario)), file=self.stdout)

    def do_acompanhar(self, usuario):
        """acompanhar USUÁRIO (atualiza a cada segundo até zerar ou receber Ctrl+C)"""
        try:
            while True:
                contagem = self.bandejao.contagem(usuario)
                print(formatar(contagem), file=self.stdout, flush=True)
                if contagem.minutos_restantes == 0:
                    break
                sleep(1)
        except KeyboardInterrupt:
            print(file=self.stdout)

    def do_fila(self, _):
        """Mostra os pedidos e suas contagens atualizadas."""
        for pedido, contagem in self.bandejao.contagens():
            print(f"{pedido.usuario}: {formatar(contagem)}", file=self.stdout)

    def do_desistir(self, usuario):
        """desistir USUÁRIO"""
        self.bandejao.desistir(usuario)

    def do_atender(self, linha):
        """atender [HORÁRIO ISO 8601] (horário opcional para simular desvios)"""
        horario = datetime.fromisoformat(linha) if linha else None
        if horario is not None and horario.tzinfo is not None:
            raise ValueError("Informe o horário local, sem fuso horário.")
        print(self.bandejao.atender(horario).usuario, file=self.stdout)

    def do_faltou(self, _):
        """Registra a ausência do primeiro usuário e chama o próximo."""
        print(self.bandejao.faltou().usuario, file=self.stdout)


def main():
    parser = argparse.ArgumentParser(description="Aplicações da Tarefa 05.")
    comandos = parser.add_subparsers(dest="aplicacao", required=True)
    indice = comandos.add_parser("indice", help="buscar termos em um TXT")
    indice.add_argument("arquivo")
    indice.add_argument("palavras", nargs="+")
    comandos.add_parser("editor", help="editar figuras na sessão atual")
    bandejao = comandos.add_parser("bandejao", help="simular a fila de retirada")
    bandejao.add_argument("--media", type=float, default=3)
    bandejao.add_argument("--limiar", type=float, default=1)
    args = parser.parse_args()
    try:
        if args.aplicacao == "indice":
            palavras = IndiceInvertido.de_arquivo(args.arquivo)
            for palavra in args.palavras:
                posicoes = ", ".join(
                    f"({p.linha}, {p.palavra})" for p in palavras.buscar(palavra)
                )
                print(f"{palavra}: {posicoes or 'sem ocorrências'}")
        elif args.aplicacao == "editor":
            ConsoleEditor().cmdloop()
        else:
            ConsoleBandejao(Bandejao(args.media, limiar_minutos=args.limiar)).cmdloop()
    except (ValueError, OSError, OverflowError) as erro:
        parser.exit(2, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
