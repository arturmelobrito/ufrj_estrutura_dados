"""Arquivo de registros e índices AVL persistidos em um diário JSON Lines."""

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
import csv
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .arvore import ArvoreBinariaBusca
from .registros import CAMPOS, TAMANHO_LINHA, Registro, chave


def _bloquear(arquivo) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            arquivo.seek(0)
            msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(arquivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as erro:
        raise OSError(
            "Não foi possível bloquear a base. Feche outra sessão em uso."
        ) from erro


def _sincronizar(arquivo) -> None:
    arquivo.flush()
    os.fsync(arquivo.fileno())


def _evento(arquivo, *itens) -> None:
    arquivo.write(json.dumps(itens, ensure_ascii=False) + "\n")


class ArquivoIndexado:
    """Gerencia uma base durante um bloco with, com exclusão mútua por arquivo."""

    def __init__(self, caminho: str | Path):
        self.caminho = Path(caminho).resolve()
        self.caminho_indice = self.caminho.with_name(
            self.caminho.name + ".indices.jsonl"
        )
        self._caminho_lock = self.caminho.with_name(self.caminho.name + ".lock")
        self._sessao = None

    def __enter__(self) -> "ArquivoIndexado":
        if self._sessao is not None:
            raise RuntimeError("A base já está aberta nesta instância.")
        with ExitStack() as pilha:
            lock = pilha.enter_context(self._caminho_lock.open("a+b"))
            _bloquear(lock)
            try:
                arquivo = self.caminho.open("r+b")
            except FileNotFoundError:
                if self.caminho_indice.exists():
                    raise FileNotFoundError(
                        "O índice existe, mas o arquivo de registros está ausente."
                    )
                arquivo = self.caminho.open("x+b")
            self._dados = pilha.enter_context(arquivo)
            tamanho = os.fstat(arquivo.fileno()).st_size
            self._linhas, resto = divmod(tamanho, TAMANHO_LINHA)
            if resto:
                self._recuperar_anexo_incompleto()
            self._invalido = False
            self._carregar_indices()
            self._sessao = pilha.pop_all()
        return self

    def __exit__(self, *_):
        try:
            self._sessao.close()
        finally:
            self._sessao = None
            self._indices.clear()

    def _verificar_sessao(self) -> None:
        if self._sessao is None:
            raise RuntimeError("Abra a base em um bloco with.")
        if self._invalido:
            raise RuntimeError(
                "Reabra a base para reconstruir os índices após a falha de gravação."
            )

    def _assinatura(self) -> list[int]:
        info = os.fstat(self._dados.fileno())
        return [
            info.st_dev,
            info.st_ino,
            info.st_size,
            info.st_mtime_ns,
            info.st_ctime_ns,
        ]

    def _recuperar_anexo_incompleto(self) -> None:
        fim_anterior = self._linhas * TAMANHO_LINHA
        dispositivo, inode, *_ = self._assinatura()
        esperado = [
            "pendente",
            "inserir",
            self._linhas + 1,
            [dispositivo, inode, fim_anterior],
        ]
        try:
            ultima = ""
            with self.caminho_indice.open(encoding="utf-8") as diario:
                for ultima in diario:
                    pass
            pendente = json.loads(ultima)
        except (FileNotFoundError, ValueError):
            pendente = None
        if pendente != esperado:
            raise ValueError("O arquivo de registros termina com uma linha incompleta.")
        self._dados.truncate(fim_anterior)
        _sincronizar(self._dados)

    def _carregar_indices(self) -> None:
        campos = ("cpf",)
        indices = {}
        try:
            with self.caminho_indice.open(encoding="utf-8") as arquivo:
                versao, *nomes = json.loads(arquivo.readline())
                if (
                    versao != 1
                    or not nomes
                    or nomes[0] != "cpf"
                    or len(set(nomes)) != len(nomes)
                    or any(c not in CAMPOS for c in nomes)
                ):
                    raise ValueError("Cabeçalho do índice inválido.")
                campos = tuple(nomes)
                indices = {
                    campo: ArvoreBinariaBusca(balancear=True) for campo in campos
                }
                assinatura = None
                for linha in arquivo:
                    acao, *dados = json.loads(linha)
                    if acao == "pendente" and len(dados) == 3:
                        assinatura = None
                    elif acao == "estado" and len(dados) == 1:
                        assinatura = dados[0]
                    elif acao in {"inserir", "remover"} and len(dados) == 2:
                        posicao, valores = dados
                        if (
                            type(posicao) is not int
                            or not 1 <= posicao <= self._linhas
                            or not isinstance(valores, list)
                            or len(valores) != len(indices)
                            or any(not isinstance(valor, str) for valor in valores)
                        ):
                            raise ValueError("Entrada inválida no diário de índices.")
                        self._aplicar_indices(indices, acao, posicao, valores)
                        assinatura = None
                    else:
                        raise ValueError("Evento inválido no diário de índices.")
                if assinatura == self._assinatura():
                    self._indices = indices
                    return
        except (FileNotFoundError, ValueError, TypeError, KeyError):
            pass
        indices.clear()
        self._reconstruir(campos)

    @staticmethod
    def _aplicar_indices(indices, acao: str, posicao: int, valores) -> None:
        for arvore, valor in zip(indices.values(), valores):
            if acao == "inserir":
                arvore.inserir((valor, posicao), posicao)
            else:
                arvore.remover((valor, posicao))

    @staticmethod
    def _valores(campos, registro: Registro) -> tuple[str, ...]:
        valores = dict(zip(CAMPOS, registro.campos))
        return tuple(chave(campo, valores[campo]) for campo in campos)

    def _reconstruir(self, campos: tuple[str, ...]) -> None:
        indices = {campo: ArvoreBinariaBusca(balancear=True) for campo in campos}
        self._dados.seek(0)
        temporario = NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            delete=False,
            dir=self.caminho.parent,
        )
        caminho = Path(temporario.name)
        try:
            with temporario:
                _evento(temporario, 1, *campos)
                for posicao in range(1, self._linhas + 1):
                    registro = Registro.ler_linha(self._dados.read(TAMANHO_LINHA))
                    if registro is None:
                        continue
                    valores = self._valores(campos, registro)
                    encontrados = indices["cpf"].intervalo(
                        (registro.cpf, 0), (registro.cpf, posicao)
                    )
                    if next(encontrados, None) is not None:
                        raise ValueError(
                            f"CPF repetido no arquivo de registros: {registro.cpf}."
                        )
                    self._aplicar_indices(indices, "inserir", posicao, valores)
                    _evento(temporario, "inserir", posicao, valores)
                _evento(temporario, "estado", self._assinatura())
                _sincronizar(temporario)
            caminho.replace(self.caminho_indice)
        finally:
            caminho.unlink(missing_ok=True)
        self._indices = indices

    @property
    def campos_indexados(self) -> tuple[str, ...]:
        self._verificar_sessao()
        return tuple(self._indices)

    def criar_indice(self, campo: str) -> None:
        self._verificar_sessao()
        if campo not in CAMPOS:
            raise ValueError(f"Campo inválido: {campo}.")
        if campo not in self._indices:
            self._reconstruir((*self._indices, campo))

    def reindexar(self) -> None:
        """Reconstrói e compacta os índices a partir dos registros ativos."""
        self._reconstruir(self.campos_indexados)

    def _arvore(self, campo: str) -> ArvoreBinariaBusca:
        self._verificar_sessao()
        try:
            return self._indices[campo]
        except KeyError:
            raise ValueError(
                f"Crie um índice para {campo} antes da consulta."
            ) from None

    def _posicoes(self, campo: str, valor: str) -> Iterator[int]:
        arvore = self._arvore(campo)
        valor = chave(campo, valor)
        for _, linha in arvore.intervalo((valor, 0), (valor, self._linhas)):
            yield linha

    def _ler(self, posicao: int) -> Registro:
        self._dados.seek((posicao - 1) * TAMANHO_LINHA)
        registro = Registro.ler_linha(self._dados.read(TAMANHO_LINHA))
        if registro is None:
            raise ValueError("Índice aponta para linha removida. Execute reindexar.")
        return registro

    def buscar(self, campo: str, valor: str) -> Iterator[tuple[int, Registro]]:
        for posicao in self._posicoes(campo, valor):
            yield posicao, self._ler(posicao)

    @contextmanager
    def _registrar_mutacao(self, acao: str, posicao: int, valores: tuple[str, ...]):
        self._invalido = True
        with self.caminho_indice.open("a", encoding="utf-8", newline="\n") as diario:
            _evento(diario, "pendente", acao, posicao, self._assinatura()[:3])
            _sincronizar(diario)
            yield
            _sincronizar(self._dados)
            self._aplicar_indices(self._indices, acao, posicao, valores)
            _evento(diario, acao, posicao, valores)
            _evento(diario, "estado", self._assinatura())
            _sincronizar(diario)
        self._invalido = False

    def inserir(self, registro: Registro) -> int:
        self._verificar_sessao()
        if next(self._posicoes("cpf", registro.cpf), None) is not None:
            raise ValueError(f"CPF já cadastrado: {registro.cpf}.")
        bruto = registro.serializar()
        valores = self._valores(self._indices, registro)
        posicao = self._linhas + 1
        with self._registrar_mutacao("inserir", posicao, valores):
            deslocamento = self._linhas * TAMANHO_LINHA
            self._dados.seek(deslocamento)
            try:
                if self._dados.write(bruto) != TAMANHO_LINHA:
                    raise OSError("Gravação incompleta do registro.")
            except OSError:
                self._dados.seek(deslocamento)
                self._dados.truncate()
                _sincronizar(self._dados)
                raise
            self._linhas = posicao
        return posicao

    def remover(self, cpf: str) -> Registro:
        posicao = next(self._posicoes("cpf", cpf), None)
        if posicao is None:
            raise KeyError(cpf)
        registro = self._ler(posicao)
        valores = self._valores(self._indices, registro)
        with self._registrar_mutacao("remover", posicao, valores):
            self._dados.seek((posicao - 1) * TAMANHO_LINHA)
            if self._dados.write(b"0") != 1:
                raise OSError("Gravação incompleta da flag de remoção.")
        return registro

    def importar_csv(self, caminho: str | Path) -> int:
        """Importa em fluxo. Se uma linha for inválida, preserva as já importadas."""
        self._verificar_sessao()
        with Path(caminho).open(encoding="utf-8-sig", newline="") as arquivo:
            leitor = csv.reader(arquivo, strict=True)
            if next(leitor, None) != list(CAMPOS):
                raise ValueError("Cabeçalho esperado: cpf,nome,nascimento.")
            quantidade = 0
            for linha in leitor:
                try:
                    if len(linha) != len(CAMPOS) or leitor.line_num != quantidade + 2:
                        raise ValueError(
                            "Cada registro deve ocupar uma linha com três campos."
                        )
                    self.inserir(Registro.de_campos(*linha))
                except ValueError as erro:
                    raise ValueError(f"Linha {leitor.line_num}: {erro}") from erro
                quantidade += 1
        return quantidade

    def exportar_csv(self, campo: str, caminho: str | Path) -> int:
        arvore = self._arvore(campo)
        destino = Path(caminho)
        arquivo = destino.open("x", encoding="utf-8", newline="")
        try:
            with arquivo:
                escritor = csv.writer(arquivo, lineterminator="\n")
                escritor.writerow(CAMPOS)
                quantidade = 0
                for _, posicao in arvore.em_ordem():
                    escritor.writerow(self._ler(posicao).campos)
                    quantidade += 1
        except BaseException:
            destino.unlink(missing_ok=True)
            raise
        return quantidade
