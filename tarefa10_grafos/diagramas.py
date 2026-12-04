"""Renderização SVG dos casos de rede, mapa e MER."""

from math import hypot
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement


def _texto(pai, x, y, texto, *, tamanho=14, cor="#172b3a", negrito=False):
    atributos = {
        "x": str(x),
        "y": str(y),
        "fill": cor,
        "font-size": str(tamanho),
        "text-anchor": "middle",
        "dominant-baseline": "central",
    }
    if negrito:
        atributos["font-weight"] = "700"
    SubElement(pai, "text", atributos).text = texto


def _linha(pai, x1, y1, x2, y2, cor, **extras):
    return SubElement(
        pai,
        "line",
        {
            "x1": str(x1),
            "y1": str(y1),
            "x2": str(x2),
            "y2": str(y2),
            "stroke": cor,
            "stroke-width": "2",
            **extras,
        },
    )


def salvar_svg(
    grafo, destino: Path, *, titulo: str, entidade_relacao: bool = False
) -> Path:
    """Desenha os exemplos com registros Posicao e pontos distintos por segmento."""
    svg = Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "width": "760",
            "height": "480",
            "viewBox": "0 0 760 480",
            "font-family": "system-ui, sans-serif",
            "role": "img",
            "aria-labelledby": "titulo",
        },
    )
    SubElement(svg, "title", id="titulo").text = titulo
    SubElement(svg, "rect", width="760", height="480", fill="#f2f6f7")
    _texto(svg, 380, 42, titulo, tamanho=24, negrito=True)
    vertices = {vertice.chave: vertice.registro for vertice in grafo.vertices}
    relacoes = []
    if grafo.dirigido:
        defs = SubElement(svg, "defs")
        seta = SubElement(
            defs,
            "marker",
            {
                "id": "seta",
                "viewBox": "0 0 10 10",
                "refX": "8",
                "refY": "5",
                "markerWidth": "6",
                "markerHeight": "6",
                "orient": "auto",
            },
        )
        SubElement(seta, "path", d="M 0 0 L 10 5 L 0 10 z", fill="#426a7c")

    for indice, aresta in enumerate(grafo.arestas):
        if entidade_relacao:
            x = 295 + 155 * indice
            y = 188 + 113 * indice
            cor = "#336b65" if indice % 2 == 0 else "#805348"
            for chave in aresta.extremidades:
                ponto = vertices[chave]
                _linha(svg, x, y, ponto.x, ponto.y, cor)
            relacoes.append((x, y, cor, aresta.rotulo, len(aresta.extremidades)))
            continue
        origem, destino_chave = aresta.extremidades
        a, b = vertices[origem], vertices[destino_chave]
        dx, dy = b.x - a.x, b.y - a.y
        tamanho = hypot(dx, dy)
        ux, uy = dx / tamanho, dy / tamanho
        extras = {"marker-end": "url(#seta)"} if grafo.dirigido else {}
        _linha(
            svg,
            a.x + ux * 25,
            a.y + uy * 25,
            b.x - ux * 30,
            b.y - uy * 30,
            "#426a7c",
            **extras,
        )
        if grafo.dirigido:
            x, y = (a.x + b.x) / 2, (a.y + b.y) / 2
            SubElement(
                svg,
                "rect",
                x=str(x - 29),
                y=str(y - 10),
                width="58",
                height="20",
                rx="5",
                fill="#f2f6f7",
            )
            _texto(svg, x, y, f"{aresta.peso:g} m", tamanho=12)

    for x, y, cor, rotulo, aridade in relacoes:
        SubElement(
            svg,
            "polygon",
            points=f"{x-80},{y} {x},{y-33} {x+80},{y} {x},{y+33}",
            fill=cor,
        )
        _texto(
            svg, x, y, f"{rotulo} ({aridade})", tamanho=13, cor="#ffffff", negrito=True
        )

    for chave, ponto in vertices.items():
        if entidade_relacao:
            SubElement(
                svg,
                "rect",
                x=str(ponto.x - 66),
                y=str(ponto.y - 18),
                width="132",
                height="36",
                rx="5",
                fill="#172b3a",
            )
            _texto(svg, ponto.x, ponto.y, ponto.nome, cor="#ffffff", negrito=True)
        else:
            SubElement(
                svg, "circle", cx=str(ponto.x), cy=str(ponto.y), r="25", fill="#172b3a"
            )
            _texto(
                svg,
                ponto.x,
                ponto.y,
                str(chave),
                tamanho=12,
                cor="#ffffff",
                negrito=True,
            )
            if grafo.dirigido:
                _texto(svg, ponto.x, ponto.y + 44, ponto.nome, tamanho=12)
    ElementTree(svg).write(destino, encoding="utf-8", xml_declaration=True)
    return destino.resolve()
