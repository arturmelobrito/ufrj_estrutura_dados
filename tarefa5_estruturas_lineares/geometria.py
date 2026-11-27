"""Editor de polilinhas e polígonos simples."""

import csv
from collections.abc import Iterable, Iterator
from fractions import Fraction
from math import dist, hypot, isfinite
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

from .estruturas import ListaEncadeadaDupla

Ponto = tuple[float, float]
_PASTA_DESENHOS = Path(__file__).resolve().parent / "desenhos"


def _ponto(coordenadas: Iterable[float]) -> Ponto:
    x, y = map(float, coordenadas)
    if not (isfinite(x) and isfinite(y)):
        raise ValueError("As coordenadas devem ser finitas.")
    return x, y


def _orientacao(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _entre(a, b, c):
    return all(min(x, y) <= z <= max(x, y) for x, y, z in zip(a, b, c))


def _simplificar_contorno(vertices: list[Ponto], fechada: bool) -> list[Ponto]:
    """Remove pontos intermediários de lados consecutivos em linha reta."""
    pontos = [(Fraction(x), Fraction(y)) for x, y in vertices]
    quantidade = len(pontos)
    indices = range(quantidade) if fechada else range(1, quantidade - 1)
    redundantes = set()
    for i in indices:
        anterior = pontos[i - 1]
        atual = pontos[i]
        seguinte = pontos[(i + 1) % quantidade]
        if (
            atual != anterior
            and atual != seguinte
            and _orientacao(anterior, atual, seguinte) == 0
            and _entre(anterior, seguinte, atual)
        ):
            redundantes.add(i)
    return [ponto for i, ponto in enumerate(vertices) if i not in redundantes]


def _intersectam(a, b, c, d):
    if any(
        max(a[i], b[i]) < min(c[i], d[i]) or max(c[i], d[i]) < min(a[i], b[i])
        for i in (0, 1)
    ):
        return False
    abc, abd = _orientacao(a, b, c), _orientacao(a, b, d)
    cda, cdb = _orientacao(c, d, a), _orientacao(c, d, b)
    return (
        (abc == 0 and _entre(a, b, c))
        or (abd == 0 and _entre(a, b, d))
        or (cda == 0 and _entre(c, d, a))
        or (cdb == 0 and _entre(c, d, b))
        or (min(abc, abd) < 0 < max(abc, abd) and min(cda, cdb) < 0 < max(cda, cdb))
    )


def _validar_figura(vertices: list[Ponto], fechada: bool) -> None:
    minimo = 3 if fechada else 2
    if len(vertices) < minimo:
        raise ValueError(f"A figura requer pelo menos {minimo} vértices.")
    if len(set(vertices)) != len(vertices):
        raise ValueError("A figura contém vértices repetidos.")
    # A orientação usa aritmética exata sobre as coordenadas armazenadas.
    pontos = [(Fraction(x), Fraction(y)) for x, y in vertices]
    lados = list(zip(pontos, pontos[1:]))
    if fechada:
        lados.append((pontos[-1], pontos[0]))
    ultimo = len(lados) - 1
    for i, (a, b) in enumerate(lados):
        for j in range(i + 1, len(lados)):
            c, d = lados[j]
            if j == i + 1 or (fechada and i == 0 and j == ultimo):
                if j == i + 1:
                    primeiro, meio, fim = a, b, d
                else:
                    primeiro, meio, fim = c, a, b
                if _orientacao(primeiro, meio, fim) == 0 and (
                    _entre(primeiro, meio, fim) or _entre(meio, fim, primeiro)
                ):
                    raise ValueError("Lados consecutivos se sobrepõem.")
            elif _intersectam(a, b, c, d):
                raise ValueError("Lados da figura se intersectam.")


class Figura:
    def __init__(self, vertices: Iterable[Ponto], *, fechada: bool = False):
        pontos = [_ponto(ponto) for ponto in vertices]
        fechada = fechada or (len(pontos) > 1 and pontos[0] == pontos[-1])
        if fechada and len(pontos) > 1 and pontos[0] == pontos[-1]:
            pontos.pop()
        self._vertices = self._validar_e_encadear(pontos, fechada)

    @staticmethod
    def _validar_e_encadear(pontos: list[Ponto], fechada: bool):
        _validar_figura(pontos, fechada)
        return ListaEncadeadaDupla(pontos, circular=fechada)

    @property
    def fechada(self) -> bool:
        return self._vertices.circular

    def __iter__(self) -> Iterator[Ponto]:
        return iter(self._vertices)

    def __len__(self) -> int:
        return len(self._vertices)

    def perimetro(self) -> float:
        pontos = list(self)
        comprimento = sum(dist(a, b) for a, b in zip(pontos, pontos[1:]))
        if self.fechada:
            comprimento += dist(pontos[-1], pontos[0])
        return comprimento

    def _intervalo(self, inicio: int, fim: int | None) -> tuple[int, int]:
        fim = len(self) if fim is None else fim
        if not 0 <= inicio < fim <= len(self):
            raise IndexError("Intervalo de vértices inválido.")
        return inicio, fim

    def substituir(
        self,
        pontos: Iterable[Ponto],
        inicio: int = 0,
        fim: int | None = None,
    ) -> None:
        """Substitui o intervalo [inicio, fim) após validar a figura resultante."""
        inicio, fim = self._intervalo(inicio, fim)
        novos = list(self)
        novos[inicio:fim] = [_ponto(ponto) for ponto in pontos]
        self._aplicar_edicao(novos)

    def _aplicar_edicao(self, pontos: list[Ponto]) -> None:
        contorno = _simplificar_contorno(pontos, self.fechada)
        self._vertices = self._validar_e_encadear(contorno, self.fechada)

    def transladar(
        self,
        vetor: Ponto,
        inicio: int = 0,
        fim: int | None = None,
    ) -> None:
        dx, dy = _ponto(vetor)
        inicio, fim = self._intervalo(inicio, fim)
        trecho = list(self)[inicio:fim]
        self.substituir(((x + dx, y + dy) for x, y in trecho), inicio, fim)

    def escalar(
        self,
        fator: float,
        inicio: int = 0,
        fim: int | None = None,
        *,
        centro: Ponto = (0, 0),
    ) -> None:
        if not isfinite(fator) or fator <= 0:
            raise ValueError("O fator deve ser positivo e finito.")
        cx, cy = _ponto(centro)
        inicio, fim = self._intervalo(inicio, fim)
        trecho = list(self)[inicio:fim]
        self.substituir(
            ((cx + (x - cx) * fator, cy + (y - cy) * fator) for x, y in trecho),
            inicio,
            fim,
        )

    @property
    def quantidade_lados(self) -> int:
        return len(self) if self.fechada else len(self) - 1

    def _indice_lado(self, inicio: int) -> int:
        if not 0 <= inicio < self.quantidade_lados:
            raise IndexError("Lado fora dos limites da figura.")
        return (inicio + 1) % len(self)

    def concatenar(self, lado: int, outra: "Figura", outro_lado: int) -> "Figura":
        """Remove os dois lados escolhidos e liga as extremidades por duas pontes."""
        if not self.fechada or not outra.fechada:
            raise ValueError("A concatenação requer duas figuras fechadas.")
        a, b = list(self), list(outra)
        seguinte = self._indice_lado(lado)
        outro_seguinte = outra._indice_lado(outro_lado)
        restante_a = a[seguinte:] + a[:seguinte]
        restante_b = b[outro_seguinte:] + b[:outro_seguinte]
        opcoes = [restante_b, restante_b[::-1]]
        opcoes.sort(
            key=lambda trecho: (
                dist(restante_a[-1], trecho[0]) + dist(trecho[-1], restante_a[0])
            )
        )
        for trecho in opcoes:
            try:
                contorno = _simplificar_contorno(restante_a + trecho, fechada=True)
                return Figura(contorno, fechada=True)
            except ValueError:
                continue
        raise ValueError("Os lados escolhidos não podem ser unidos sem interseções.")

    def sweep(self, lado: int, trajetoria: Iterable[Ponto]) -> None:
        """Desliza um lado sem girá-lo, seguindo os deslocamentos da trajetória."""
        pontos = list(self)
        seguinte = self._indice_lado(lado)
        caminho = [_ponto(ponto) for ponto in trajetoria]
        if len(caminho) < 2:
            raise ValueError("A trajetória requer pelo menos dois pontos.")
        ox, oy = caminho[0]
        ax, ay = pontos[lado]
        bx, by = pontos[seguinte]
        trilha_a = [_ponto((ax + (x - ox), ay + (y - oy))) for x, y in caminho]
        trilha_b = [_ponto((bx + (x - ox), by + (y - oy))) for x, y in caminho]
        if seguinte == 0:
            novos = trilha_b[::-1] + pontos[1:lado] + trilha_a
        else:
            novos = pontos[:lado] + trilha_a + trilha_b[::-1] + pontos[seguinte + 1 :]
        self._aplicar_edicao(novos)


class EditorFiguras:
    def __init__(self):
        self._figuras = ListaEncadeadaDupla(chave=lambda entrada: entrada[0])

    def nomes(self) -> tuple[str, ...]:
        return tuple(nome for nome, _ in self._figuras)

    def criar(self, nome: str, vertices: Iterable[Ponto], *, fechada=False) -> Figura:
        figura = Figura(vertices, fechada=fechada)
        self._adicionar(nome, figura)
        return figura

    def _adicionar(self, nome: str, figura: Figura) -> None:
        if not nome.strip():
            raise ValueError("Informe um nome para a figura.")
        if nome in self.nomes():
            raise ValueError(f"Já existe uma figura com o nome {nome!r}.")
        self._figuras.inserir_fim((nome, figura))

    def obter(self, nome: str) -> Figura:
        return self._figuras.consultar_chave(nome)[1]

    def remover(self, nome: str) -> Figura:
        return self._figuras.remover_chave(nome)[1]

    def concatenar(
        self, nome: str, primeira: str, lado: int, segunda: str, outro_lado: int
    ) -> Figura:
        figura = self.obter(primeira).concatenar(lado, self.obter(segunda), outro_lado)
        self._adicionar(nome, figura)
        return figura

    def importar_csv(
        self, caminho: str | Path, nome: str | None = None
    ) -> tuple[str, ...]:
        """Lê figura,fechada,x,y de CSV ou TXT em UTF-8, importando atomicamente."""
        grupos: dict[str, tuple[bool, list[Ponto]]] = {}
        with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
            linhas = csv.reader(arquivo, strict=True)
            if next(linhas, None) != ["figura", "fechada", "x", "y"]:
                raise ValueError("Cabeçalho esperado: figura,fechada,x,y.")
            for linha in linhas:
                if not linha:
                    continue
                if len(linha) != 4:
                    raise ValueError(
                        f"Esperadas quatro colunas na linha {linhas.line_num}."
                    )
                figura, fechada, x, y = (campo.strip() for campo in linha)
                if not figura or fechada not in {"0", "1"}:
                    raise ValueError(
                        f"Nome ou fechamento inválido na linha {linhas.line_num}."
                    )
                fecha, pontos = grupos.setdefault(figura, (fechada == "1", []))
                if fecha != (fechada == "1"):
                    raise ValueError(f"Fechamento inconsistente para {figura!r}.")
                pontos.append(_ponto((x, y)))
        if nome is not None:
            grupos = {nome: grupos[nome]}
        repetidos = grupos.keys() & set(self.nomes())
        if repetidos:
            raise ValueError(f"Figuras já existentes: {', '.join(sorted(repetidos))}.")
        novas = [
            (n, Figura(pontos, fechada=fecha)) for n, (fecha, pontos) in grupos.items()
        ]
        for entrada in novas:
            self._figuras.inserir_fim(entrada)
        return tuple(grupos)

    def desenhar(
        self,
        caminho: str | Path,
        nome: str | None = None,
        *outros_nomes: str,
        origem: bool = False,
    ) -> Path:
        """Gera um SVG com a coleção inteira ou numera os lados das figuras escolhidas."""
        nomes = outros_nomes if nome is None else (nome, *outros_nomes)
        figuras = (
            [(titulo, self.obter(titulo)) for titulo in nomes]
            if nomes
            else list(self._figuras)
        )
        if not figuras:
            raise ValueError("Crie ao menos uma figura para desenhar.")
        series = [
            (titulo, figura, [(Fraction(x), Fraction(y)) for x, y in figura])
            for titulo, figura in figuras
        ]
        pontos = [ponto for _, _, vertices in series for ponto in vertices]
        ponto_origem = (Fraction(0), Fraction(0))
        if origem:
            pontos.append(ponto_origem)
        menor_x = min(x for x, _ in pontos)
        maior_x = max(x for x, _ in pontos)
        menor_y = min(y for _, y in pontos)
        maior_y = max(y for _, y in pontos)
        escala = 540 / max(maior_x - menor_x, maior_y - menor_y)

        def projetar(x: Fraction, y: Fraction) -> Ponto:
            return (
                float(30 + (x - menor_x) * escala),
                float(30 + (maior_y - y) * escala),
            )

        svg = Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 600 600")
        SubElement(svg, "rect", width="600", height="600", fill="#fafafa")
        rotulos = Element(
            "g",
            {
                "font-family": "sans-serif",
                "font-size": "14",
                "font-weight": "bold",
                "text-anchor": "middle",
                "dominant-baseline": "central",
                "paint-order": "stroke",
                "stroke": "#fafafa",
                "stroke-width": "3",
                "stroke-linejoin": "round",
            },
        )
        cores = ("#145da0", "#ab3e27", "#26734d", "#6d43a6")
        for i, (titulo, figura, vertices) in enumerate(series):
            cor = cores[i % len(cores)]
            projetados = [projetar(x, y) for x, y in vertices]
            desenho = SubElement(
                svg,
                "polygon" if figura.fechada else "polyline",
                points=" ".join(f"{x:.6f},{y:.6f}" for x, y in projetados),
                fill="none",
                stroke=cor,
                attrib={"stroke-width": "2", "stroke-linejoin": "round"},
            )
            SubElement(desenho, "title").text = titulo
            if nomes:
                for lado in range(figura.quantidade_lados):
                    ax, ay = projetados[lado]
                    bx, by = projetados[figura._indice_lado(lado)]
                    x, y = (ax + bx) / 2, (ay + by) / 2
                    dx, dy = bx - ax, by - ay
                    comprimento = hypot(dx, dy)
                    if comprimento:
                        x -= 11 * dy / comprimento
                        y += 11 * dx / comprimento
                    texto = SubElement(
                        rotulos, "text", x=f"{x:.6f}", y=f"{y:.6f}", fill=cor
                    )
                    texto.text = str(lado)
        if nomes:
            svg.append(rotulos)
        if origem:
            x, y = projetar(*ponto_origem)
            direita = x <= 550
            marcador = SubElement(svg, "g", id="origem", fill="#1e293b")
            SubElement(
                marcador,
                "circle",
                cx=f"{x:.6f}",
                cy=f"{y:.6f}",
                r="4",
                stroke="#fafafa",
                attrib={"stroke-width": "2"},
            )
            texto = SubElement(
                marcador,
                "text",
                x=f"{x + (9 if direita else -9):.6f}",
                y=f"{y + (16 if y < 48 else -9):.6f}",
                stroke="#fafafa",
                attrib={
                    "font-family": "sans-serif",
                    "font-size": "13",
                    "font-weight": "bold",
                    "text-anchor": "start" if direita else "end",
                    "paint-order": "stroke",
                    "stroke-width": "3",
                },
            )
            texto.text = "(0, 0)"
        destino = Path(caminho)
        if destino.parent == Path("."):
            _PASTA_DESENHOS.mkdir(exist_ok=True)
            destino = _PASTA_DESENHOS / destino.name
        destino = destino.resolve()
        ElementTree(svg).write(destino, encoding="utf-8", xml_declaration=True)
        return destino
