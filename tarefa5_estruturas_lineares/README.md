# Tarefa 05 — Estruturas lineares

[Enunciado da tarefa (PDF)](Tarefa%2005%20-%20Estruturas%20Lineares.pdf)

## Preparação

Abra o terminal na raiz do repositório. Use Python 3.10 ou superior. O arquivo
`requirements.txt` registra as dependências e contém apenas um comentário porque a
tarefa usa a biblioteca padrão.

### Windows (PowerShell)

Instale o [Python para Windows](https://www.python.org/downloads/windows/) caso
ainda não tenha o comando `py`.

```powershell
py -3 -m venv tarefa5_estruturas_lineares/.venv-win
$python = ".\tarefa5_estruturas_lineares\.venv-win\Scripts\python.exe"
& $python -m pip install -r tarefa5_estruturas_lineares/requirements.txt
```

Em uma nova sessão do PowerShell, repita a linha que define `$python`.

### WSL (Ubuntu ou Debian)

Se precisar instalar o Python e o módulo de ambientes virtuais, execute
`sudo apt update` e `sudo apt install python3 python3-venv` dentro do WSL.

```bash
python3 -m venv tarefa5_estruturas_lineares/.venv-wsl
source tarefa5_estruturas_lineares/.venv-wsl/bin/activate
python -m pip install -r tarefa5_estruturas_lineares/requirements.txt
```

Em um novo terminal WSL, repita a linha com `source`. Os ambientes virtuais têm
nomes distintos para permitir o uso da mesma cópia do repositório nos dois sistemas.

## Índice invertido

**Windows (PowerShell)**

```powershell
& $python -m tarefa5_estruturas_lineares indice tarefa5_estruturas_lineares/exemplos/texto.txt árvore caminho ausente
```

**WSL**

```bash
python -m tarefa5_estruturas_lineares indice tarefa5_estruturas_lineares/exemplos/texto.txt árvore caminho ausente
```

Cada ocorrência é um par `(linha, posição da palavra)`, contado a partir de 1. O arquivo deve estar em UTF-8. As buscas ignoram diferenças de maiúsculas e minúsculas e reconhecem formas compostas e decompostas das letras acentuadas. Pontuação, hífens e sublinhados separam palavras.

## Editor de figuras

**Windows (PowerShell)**

```powershell
& $python -m tarefa5_estruturas_lineares editor
```

**WSL**

```bash
python -m tarefa5_estruturas_lineares editor
```

A sequência abaixo carrega as figuras de exemplo, cria uma união e aplica um sweep.

```text
importar tarefa5_estruturas_lineares/exemplos/figuras.csv
listar
perimetro quadrado
desenhar lados.svg quadrado vizinho --abrir
concatenar uniao quadrado 1 vizinho 3
desenhar uniao.svg uniao --abrir
sweep quadrado 1 0,0 1,1 3,1
vertices quadrado
desenhar sweep.svg quadrado --abrir
sair
```

O CSV ou TXT em UTF-8 usa o cabeçalho `figura,fechada,x,y`, com uma linha por vértice. Use `0` para figura aberta e `1` para fechada. Repetir o primeiro ponto no fim também fecha a figura. Use `importar ARQUIVO NOME` para carregar uma figura específica.

| Comando | Operação |
| --- | --- |
| `criar NOME aberta\|fechada X,Y X,Y ...` | Cria uma figura na sessão. |
| `editar NOME INICIO FIM X,Y ...` | Substitui os vértices do intervalo `[INICIO, FIM)`. |
| `transladar NOME DX DY [INICIO [FIM]]` | Desloca o intervalo ou a figura inteira. |
| `escalar NOME FATOR [INICIO [FIM]]` | Aplica um fator positivo em relação à origem. |
| `concatenar NOVA A LADO_A B LADO_B` | Une duas figuras fechadas apagando os lados indicados e traçando duas ligações. |
| `sweep NOME LADO X,Y X,Y ...` | Desliza o lado conforme os deslocamentos relativos ao primeiro ponto da trajetória. |
| `remover NOME` | Remove uma figura da sessão. |
| `desenhar ARQUIVO.svg [NOME ...] [--origem] [--abrir]` | Desenha e numera os lados das figuras escolhidas. Sem nomes, desenha toda a coleção. |

Use `desenhar com_origem.svg quadrado --origem --abrir` para marcar o ponto
`(0, 0)`, que é a referência do comando `escalar`. Com `--origem`, o
enquadramento inclui o ponto mesmo quando a figura está longe dele.

Quando você informa só o nome do arquivo, o editor salva o SVG em
`tarefa5_estruturas_lineares/desenhos/` e cria a pasta se necessário. Para usar
outra pasta, informe o caminho de destino. Coloque entre aspas os caminhos com
espaços.

No Windows, `--abrir` usa o aplicativo associado a arquivos SVG. No WSL, o
editor converte o caminho e solicita a abertura pelo Windows. Se essa integração
estiver indisponível, execute `explorer.exe tarefa5_estruturas_lineares/desenhos`
na raiz do repositório para encontrar os arquivos do exemplo.

Os números impressos ao lado dos segmentos correspondem aos índices usados em
`sweep` e `concatenar`. O lado `0` liga o vértice `0` ao `1`. Em uma figura
fechada, o último lado liga o último vértice ao primeiro. Ao desenhar toda a
coleção sem listar nomes, o SVG exibe só os contornos.

Após uma edição, translação, escala, concatenação ou sweep, o editor revisa
o contorno e funde segmentos consecutivos que seguem na mesma reta e no
mesmo sentido. A numeração dos lados acompanha os vértices que restam.
Por exemplo, no quadrado do CSV, `sweep quadrado 2 0,0 0,1` alonga as duas
laterais e forma um retângulo com quatro lados.

Para alterar só o vértice `i`, use o intervalo `[i, i+1)`. O comando `vertices` mostra os índices. Para uma figura aberta, `perimetro` mede o comprimento da polilinha. Uma edição que produzir cruzamento, sobreposição ou vértice repetido é rejeitada.

## Fila do bandejão

**Windows (PowerShell)**

```powershell
& $python -m tarefa5_estruturas_lineares bandejao --media 3 --limiar 1
```

**WSL**

```bash
python -m tarefa5_estruturas_lineares bandejao --media 3 --limiar 1
```

```text
estimar
entrar Ana
entrar Bia
entrar Caio
fila
desistir Bia
contagem Caio
faltou
atender
sair
```

Com a fila vazia, o primeiro pedido pode ser retirado imediatamente. Os horários seguintes são espaçados pelo tempo médio. Use `acompanhar USUÁRIO` para atualizar a contagem a cada segundo. Use `atender AAAA-MM-DD HH:MM:SS` com um horário local para simular retirada antes ou depois da previsão. Se o desvio atingir o limiar, o próximo horário é calculado a partir da retirada real. Se o primeiro usuário faltar, o próximo herda o horário reservado.

## Estruturas e testes

As classes `ListaEncadeadaSimples`, `ListaEncadeadaDupla`, `Fila` e `Deque` estão em `estruturas.py`. O construtor aceita um iterável, uma capacidade opcional e uma função de chave opcional. Os índices começam em 0 e a inserção também aceita a posição `len(estrutura)`. Consultas devolvem o objeto armazenado. Operações por chave usam a primeira ocorrência e lançam `KeyError` quando não há ocorrência. Use `consultar_proximo` após `consultar_chave` para buscar as repetições da mesma chave. Mutações através da estrutura reiniciam esse percurso.

`concatenar` e `inserir_lista` transferem os nós da origem para o destino e esvaziam a origem. `separar` e `separar_chave` destacam a cauda a partir da posição indicada, inclusive. A lista dupla aceita `circular=True` e percurso por `reversed`. Para FIFO, use `enfileirar` e `desenfileirar`.

**Windows (PowerShell)**

```powershell
& $python -m unittest discover -s tarefa5_estruturas_lineares/tests -v
```

**WSL**

```bash
python -m unittest discover -s tarefa5_estruturas_lineares/tests -v
```

## Entrega

- [Relatório de análise crítica](relatorio.pdf)
- [Folha de rosto avulsa](folha_de_rosto.pdf)

Para recompilar o relatório com XeLaTeX, execute `xelatex -output-directory=tarefa5_estruturas_lineares tarefa5_estruturas_lineares/relatorio.tex` duas vezes.
