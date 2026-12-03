"""Formato UTF-8 com linhas de tamanho fixo para acesso direto por seek."""

from dataclasses import dataclass
from datetime import date
import re
import unicodedata

CAMPOS = ("cpf", "nome", "nascimento")
BYTES_NOME = 120
TAMANHO_LINHA = 1 + 3 + 11 + BYTES_NOME + 10 + 1


def _cpf(valor: str) -> str:
    if re.fullmatch(r"[0-9]{11}", valor) is None:
        raise ValueError("O CPF deve ter 11 dígitos, incluindo zeros iniciais.")
    return valor


def _nome(valor: str) -> str:
    valor = unicodedata.normalize("NFC", valor.strip())
    if not valor or not valor.isprintable() or "|" in valor:
        raise ValueError(
            "Informe um nome sem barras verticais ou caracteres de controle."
        )
    if len(valor.encode("utf-8")) > BYTES_NOME:
        raise ValueError(f"O nome deve ocupar até {BYTES_NOME} bytes em UTF-8.")
    return valor


def _nascimento(valor: str) -> date:
    data = date.fromisoformat(valor)
    if valor != data.isoformat():
        raise ValueError("Informe a data no formato AAAA-MM-DD.")
    return data


@dataclass(frozen=True, slots=True)
class Registro:
    cpf: str
    nome: str
    nascimento: date

    def __post_init__(self):
        _cpf(self.cpf)
        object.__setattr__(self, "nome", _nome(self.nome))
        if type(self.nascimento) is not date:
            raise TypeError("O nascimento deve ser uma data.")

    @property
    def campos(self) -> tuple[str, str, str]:
        return self.cpf, self.nome, self.nascimento.isoformat()

    @classmethod
    def de_campos(cls, cpf: str, nome: str, nascimento: str) -> "Registro":
        return cls(cpf, nome, _nascimento(nascimento))

    def serializar(self) -> bytes:
        cpf, nome, nascimento = self.campos
        return (
            b"|".join(
                (
                    b"1",
                    cpf.encode("ascii"),
                    nome.encode("utf-8").ljust(BYTES_NOME),
                    nascimento.encode("ascii"),
                )
            )
            + b"\n"
        )

    @classmethod
    def ler_linha(cls, dados: bytes) -> "Registro | None":
        if (
            len(dados) != TAMANHO_LINHA
            or dados[-1:] != b"\n"
            or dados[1:2] != b"|"
            or dados[13:14] != b"|"
            or dados[-12:-11] != b"|"
        ):
            raise ValueError("Linha inválida no arquivo de registros.")
        if dados[:1] == b"0":
            return None
        if dados[:1] != b"1":
            raise ValueError("Flag inválida no arquivo de registros.")
        _, cpf, nome, data = dados[:-1].decode("utf-8").split("|")
        return cls.de_campos(cpf, nome, data)


def chave(campo: str, valor: str) -> str:
    if campo == "cpf":
        return _cpf(valor)
    if campo == "nome":
        return unicodedata.normalize("NFC", _nome(valor).casefold())
    if campo == "nascimento":
        return _nascimento(valor).isoformat()
    raise ValueError(f"Campo inválido: {campo}.")
