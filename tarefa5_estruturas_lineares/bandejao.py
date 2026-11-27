"""Fila FIFO com previsão de retirada baseada na posição."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import isfinite

from .estruturas import Fila


@dataclass(frozen=True, slots=True)
class Pedido:
    usuario: str


@dataclass(frozen=True, slots=True)
class Contagem:
    agora: datetime
    retirada: datetime
    posicao: int

    @property
    def minutos_restantes(self) -> float:
        return max(0, (self.retirada - self.agora).total_seconds()) / 60


class Bandejao:
    def __init__(
        self,
        minutos_por_usuario: float,
        *,
        limiar_minutos: float = 1,
        relogio: Callable[[], datetime] = datetime.now,
    ):
        if not isfinite(minutos_por_usuario) or minutos_por_usuario <= 0:
            raise ValueError("O tempo médio deve ser positivo e finito.")
        if not isfinite(limiar_minutos) or limiar_minutos < 0:
            raise ValueError("O limiar deve ser não negativo e finito.")
        self._intervalo = timedelta(minutes=minutos_por_usuario)
        if not self._intervalo:
            raise ValueError("O tempo médio deve ser de pelo menos um microssegundo.")
        self._limiar = timedelta(minutes=limiar_minutos)
        self._relogio = relogio
        self._fila = Fila(chave=lambda pedido: pedido.usuario)
        self._primeira_retirada: datetime | None = None

    def __len__(self) -> int:
        return len(self._fila)

    def _contagem(self, posicao: int, agora: datetime) -> Contagem:
        base = self._primeira_retirada if self._primeira_retirada is not None else agora
        return Contagem(agora, base + posicao * self._intervalo, posicao + 1)

    def estimativa(self) -> Contagem:
        """Prevê o horário de quem entrar agora, sem alterar a fila."""
        return self._contagem(len(self), self._relogio())

    def entrar(self, usuario: str) -> Contagem:
        if not usuario.strip():
            raise ValueError("Informe o nome do usuário.")
        if any(pedido.usuario == usuario for pedido in self._fila):
            raise ValueError(f"{usuario!r} já está na fila.")
        previsao = self.estimativa()
        self._fila.enfileirar(Pedido(usuario))
        if self._primeira_retirada is None:
            self._primeira_retirada = previsao.retirada
        return previsao

    def contagem(self, usuario: str) -> Contagem:
        for posicao, pedido in enumerate(self._fila):
            if pedido.usuario == usuario:
                return self._contagem(posicao, self._relogio())
        raise KeyError(usuario)

    def contagens(self) -> Iterator[tuple[Pedido, Contagem]]:
        agora = self._relogio()
        for posicao, pedido in enumerate(self._fila):
            yield pedido, self._contagem(posicao, agora)

    def desistir(self, usuario: str) -> Pedido:
        pedido = self._fila.remover_chave(usuario)
        if self._fila.vazia():
            self._primeira_retirada = None
        return pedido

    def atender(self, horario_real: datetime | None = None) -> Pedido:
        """Atende a frente e reajusta a base se o desvio atingir o limiar."""
        self._fila.frente()
        real = self._relogio() if horario_real is None else horario_real
        prevista = self._primeira_retirada
        referencia = real if abs(real - prevista) >= self._limiar else prevista
        proxima = referencia + self._intervalo if len(self) > 1 else None
        pedido = self._fila.desenfileirar()
        self._primeira_retirada = proxima
        return pedido

    def faltou(self) -> Pedido:
        """Retira quem faltou para que o próximo ocupe o mesmo horário."""
        pedido = self._fila.desenfileirar()
        if self._fila.vazia():
            self._primeira_retirada = None
        return pedido
