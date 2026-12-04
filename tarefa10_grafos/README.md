# Tarefa 10 — Grafos, dígrafos, multigrafos e hipergrafos

[Enunciado da tarefa (PDF)](Tarefa%2010%20-%20Grafos.pdf)

O mesmo conjunto de algoritmos pode ser executado sobre quatro formas de
armazenamento. O projeto inclui uma rede de amizades, um mapa de ruas com
pesos, um autômato para notação científica e um diagrama entidade-relacionamento.

## Preparação e execução

Execute os comandos na raiz do repositório. Use Python 3.10 ou superior.
O `requirements.txt` registra o uso da biblioteca padrão.

### Windows (PowerShell)

Se precisar do comando `py`, instale o [Python para Windows](https://www.python.org/downloads/windows/).

```powershell
py -3 -m venv tarefa10_grafos/.venv-win
$pythonGrafos = ".\tarefa10_grafos\.venv-win\Scripts\python.exe"
& $pythonGrafos -m pip install -r tarefa10_grafos/requirements.txt
New-Item -ItemType Directory -Force tarefa10_grafos/saida | Out-Null
& $pythonGrafos -X utf8 -m tarefa10_grafos --armazenamento adjacencia rede --origem Ana --destino Dora --svg tarefa10_grafos/saida/rede.svg
& $pythonGrafos -X utf8 -m tarefa10_grafos --armazenamento matriz-incidencia ruas --origem A --destino E --svg tarefa10_grafos/saida/ruas.svg
& $pythonGrafos -X utf8 -m tarefa10_grafos automato -- "1e5" "-.5E+2" "3.14"
& $pythonGrafos -X utf8 -m tarefa10_grafos mer --svg tarefa10_grafos/saida/mer.svg
Invoke-Item tarefa10_grafos/saida/mer.svg
& $pythonGrafos -m tarefa10_grafos benchmark --vertices 120 --repeticoes 15
& $pythonGrafos -m unittest discover -s tarefa10_grafos/tests -v
```

Em cada nova sessão, repita a linha que define `$pythonGrafos`.

### WSL (Ubuntu ou Debian)

Se precisar instalar o Python e o módulo de ambientes virtuais, execute
`sudo apt update` e `sudo apt install python3 python3-venv`.

```bash
python3 -m venv tarefa10_grafos/.venv-wsl
source tarefa10_grafos/.venv-wsl/bin/activate
python -m pip install -r tarefa10_grafos/requirements.txt
mkdir -p tarefa10_grafos/saida
python -m tarefa10_grafos --armazenamento adjacencia rede --origem Ana --destino Dora --svg tarefa10_grafos/saida/rede.svg
python -m tarefa10_grafos --armazenamento matriz-incidencia ruas --origem A --destino E --svg tarefa10_grafos/saida/ruas.svg
python -m tarefa10_grafos automato -- '1e5' '-.5E+2' '3.14'
python -m tarefa10_grafos mer --svg tarefa10_grafos/saida/mer.svg
python -m tarefa10_grafos benchmark --vertices 120 --repeticoes 15
python -m unittest discover -s tarefa10_grafos/tests -v
```

Use `explorer.exe .` com a integração Windows–WSL para abrir os SVGs no
gerenciador de arquivos. Em cada nova sessão WSL, reative o ambiente com
`source tarefa10_grafos/.venv-wsl/bin/activate`.

## Comandos e escolhas de modelagem

| Comando | Comportamento |
| --- | --- |
| `rede` | Executa BFS e DFS a partir da origem. Com `--destino`, exibe a cadeia com menos apresentações. `--svg` gera o desenho. |
| `ruas` | Executa BFS e DFS. Com `--destino`, Dijkstra calcula o menor trajeto considerando as mãos únicas e as distâncias. `--svg` gera o mapa. |
| `automato -- TEXTO ...` | Processa um caractere por vez. A tabela do PDF só aceita ao chegar ao estado `q8`, após os dígitos do expoente. O separador `--` permite passar textos iniciados por `-`. |
| `mer` | Apresenta relações ternária e quaternária e gera o diagrama. O caminho padrão é `mer.svg`. |
| `benchmark` | Imprime CSV de quatro topologias sintéticas geradas com a mesma semente por representação. Mede BFS e DFS em todas e Dijkstra no mapa de ruas. |

O parâmetro global `--armazenamento`, quando utilizado, vem antes do comando.
Ele aceita `arestas`, `adjacencia`, `matriz-adjacencia` ou
`matriz-incidencia`. O benchmark percorre as quatro opções. Sua coluna
`bytes_retidos` mede as alocações Python rastreadas e ainda vivas após a
construção. Ela inclui o catálogo comum e o índice da representação.
Os tempos são medianas em microssegundos após um aquecimento. O programa
mede os algoritmos com o rastreamento de memória desativado.

## Organização do código

- `grafos.py` define `Grafo`, `Digrafo`, `Multigrafo` e `Hipergrafo`.
  Cada vértice tem uma chave hashável e um registro opcional. Use
  `adicionar_vertice` e `adicionar_aresta` para construir estruturas próprias.
  O multigrafo pode ser orientado. Cada aresta tem ID, peso e rótulo opcionais.
- `algoritmos.py` reúne BFS, DFS, caminho por número de arestas e Dijkstra.
  Pesos de arestas são finitos. Dijkstra exige pesos não negativos.
- `exemplos.py` contém os quatro cenários. `diagramas.py` desenha as
  instâncias de rede, mapa e MER com as coordenadas dos exemplos.
- `benchmark.py` contém a geração de carga e as medições.

A lista de arestas mantém o catálogo como estrutura principal. A lista de
adjacência indexa as referências às saídas. Na matriz de adjacência, células
armazenam IDs. A diagonal representa laços, uma célula pode ter vários IDs
e uma hiperaresta mantém um único ID compartilhado pelas projeções entre
pares de membros. Na matriz de incidência, cada aresta tem uma coluna.
Um arco usa `-1` na origem e `1` no destino, um laço usa `2`, e uma
aresta não direcionada ou hiperaresta usa `1` em cada membro distinto.

## Entrega

- [Relatório de análise crítica e post-mortem de IA](relatorio.pdf)
- [Folha de rosto](folha_de_rosto.pdf)

Para recompilar os PDFs com XeLaTeX, execute `xelatex relatorio.tex` e
`xelatex folha_de_rosto.tex` a partir da pasta da tarefa.
