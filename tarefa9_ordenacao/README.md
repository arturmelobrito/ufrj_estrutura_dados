# Tarefa 09 — Ordenação externa por MergeSort

[Enunciado da tarefa (PDF)](Tarefa%2009%20-%20Ordenacao.pdf)

O programa ordena um CSV UTF-8 com cabeçalho mesmo quando o arquivo excede
o espaço reservado ao lote de ordenação. A chave pode ser identificada pelo
nome ou pela posição da coluna, e os empates mantêm a ordem original.

## Preparação

Execute os comandos na raiz do repositório. Use CPython 3.10 ou superior.
O `requirements.txt` registra que a tarefa usa a biblioteca padrão.

### Windows (PowerShell)

Instale o [Python para Windows](https://www.python.org/downloads/windows/) se
precisar do comando `py`.

```powershell
py -3 -m venv tarefa9_ordenacao/.venv-win
$pythonTarefa = ".\tarefa9_ordenacao\.venv-win\Scripts\python.exe"
& $pythonTarefa -m pip install -r tarefa9_ordenacao/requirements.txt
New-Item -ItemType Directory -Force tarefa9_ordenacao/dados | Out-Null
& $pythonTarefa -m tarefa9_ordenacao ordenar tarefa9_ordenacao/exemplos/pequeno.csv tarefa9_ordenacao/dados/pequeno_ordenado.csv --coluna id --tipo inteiro --ordem asc --buffer-bytes 1024
```

Em uma nova sessão, repita a linha que define `$pythonTarefa`.

### WSL (Ubuntu ou Debian)

Se precisar do Python ou de `venv`, execute `sudo apt update` e
`sudo apt install python3 python3-venv` dentro do WSL.

```bash
python3 -m venv tarefa9_ordenacao/.venv-wsl
source tarefa9_ordenacao/.venv-wsl/bin/activate
python -m pip install -r tarefa9_ordenacao/requirements.txt
mkdir -p tarefa9_ordenacao/dados
python -m tarefa9_ordenacao ordenar tarefa9_ordenacao/exemplos/pequeno.csv tarefa9_ordenacao/dados/pequeno_ordenado.csv --coluna id --tipo inteiro --ordem asc --buffer-bytes 1024
```

Em uma nova sessão, reative o ambiente com `source`.

## Experimento com vários runs

Gere um CSV sintético de 20 mil registros com IDs únicos e ordene-o com
um buffer estimado de 64 KiB. O exemplo ocupa cerca de 719 mil bytes em disco.

**Windows (PowerShell)**

```powershell
& $pythonTarefa -m tarefa9_ordenacao gerar tarefa9_ordenacao/dados/pessoas.csv --linhas 20000
& $pythonTarefa -m tarefa9_ordenacao ordenar tarefa9_ordenacao/dados/pessoas.csv tarefa9_ordenacao/dados/ordenado.csv --indice 0 --tipo inteiro --ordem desc --buffer-bytes 65536
```

**WSL**

```bash
python -m tarefa9_ordenacao gerar tarefa9_ordenacao/dados/pessoas.csv --linhas 20000
python -m tarefa9_ordenacao ordenar tarefa9_ordenacao/dados/pessoas.csv tarefa9_ordenacao/dados/ordenado.csv --indice 0 --tipo inteiro --ordem desc --buffer-bytes 65536
```

Escolha um caminho novo ao gerar o CSV. O comando de ordenação informa a
quantidade de registros, a quantidade de runs e intercalações, o tamanho
do maior run em registros e o pico estimado do lote em bytes.

| Opção | Função |
| --- | --- |
| `--coluna NOME` | Identifica a coluna pelo cabeçalho. |
| `--indice POSICAO` | Identifica a coluna pela posição, começando em zero. |
| `--ordem asc\|desc` | Escolhe a direção. O padrão é `asc`. |
| `--tipo texto\|inteiro\|decimal` | Define a comparação. O padrão é `texto`, com ordem lexicográfica de Unicode. Use texto em identificadores de largura fixa, como CPF. |
| `--buffer-bytes N` | Define o orçamento estimado do lote em bytes. O padrão é 8 MiB. |
| `--delimitador CARACTERE` | Define o separador. Por exemplo, use `--delimitador ";"` para ponto e vírgula. |

Os campos da chave devem estar preenchidos. A saída preserva o cabeçalho e
todos os valores dos campos, com codificação UTF-8. O caminho de saída é
substituído somente após a ordenação concluir. Indique uma pasta de saída
existente.

## Funcionamento

1. **Divisão** — O leitor percorre o CSV e acumula registros até o lote
   atingir o orçamento. Cada lote é ordenado de forma estável em memória e
   gravado como um run temporário.
2. **Conquista e fusão** — A rotina divide recursivamente a faixa de runs.
   Ao combinar duas metades, lê um registro candidato de cada arquivo,
   grava o menor ou maior e avança no arquivo escolhido. O candidato da
   metade esquerda tem prioridade nos empates.
3. **Saída** — Cada fusão apaga seus runs de entrada após gravar o novo
   run. O último é movido para o destino. O diretório temporário é limpo
   ao sair da ordenação, inclusive nos erros tratados.

O limite estima o tamanho dos objetos do lote, incluindo campos, chaves,
referências e espaço auxiliar da ordenação. A leitura do próximo registro, os
buffers do CSV e a memória do interpretador ficam fora dessa estimativa. Um
registro maior que o orçamento é rejeitado com a estimativa necessária. A
leitura de campos individuais também segue o limite padrão do módulo `csv`.

`ordenacao.py` implementa as fases do MergeSort externo, `dados.py` gera
o conjunto sintético e `__main__.py` oferece os comandos. Em Python, use
`ordenar_csv(entrada, saida, coluna, ordem="desc", tipo="inteiro")`.

## Testes

**Windows (PowerShell)**

```powershell
& $pythonTarefa -m unittest discover -s tarefa9_ordenacao/tests -v
```

**WSL**

```bash
python -m unittest discover -s tarefa9_ordenacao/tests -v
```

Os testes cobrem múltiplos runs, ambos os sentidos, empates, tipos de chave,
CSV com campos citados, execução no terminal e limpeza após falhas.

## Entrega

- [Relatório de análise crítica](relatorio.pdf)
- [Folha de rosto](folha_de_rosto.pdf)
- [Repositório do trabalho](https://github.com/arturmelobrito/ufrj_estrutura_dados)

Para recompilar os PDFs com XeLaTeX, execute os comandos da pasta da tarefa.

```text
xelatex relatorio.tex
xelatex folha_de_rosto.tex
```
