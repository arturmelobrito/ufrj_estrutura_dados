# Tarefa 08 — Tabela hash

[Enunciado da tarefa (PDF)](Tarefa%2008%20-%20Tabela%20Hash.pdf)

A atividade implementa uma tabela hash configurável e a usa para deduplicar
registros de um CSV por uma chave inteira. Quando várias linhas têm a mesma
chave, a saída mantém a primeira na ordem em que apareceu.

## Preparação

Use Python 3.10 ou superior e execute os comandos na raiz do repositório.
A aplicação e os testes usam apenas a biblioteca padrão.

### Windows (PowerShell)

Instale o [Python para Windows](https://www.python.org/downloads/windows/) se
precisar do comando `py`.

```powershell
py -3 -m venv tarefa8_tabela_hash/.venv-win
$pythonTarefa = ".\tarefa8_tabela_hash\.venv-win\Scripts\python.exe"
& $pythonTarefa -m pip install -r tarefa8_tabela_hash/requirements.txt
New-Item -ItemType Directory -Force tarefa8_tabela_hash/dados | Out-Null
& $pythonTarefa -m tarefa8_tabela_hash deduplicar tarefa8_tabela_hash/exemplos/pessoas.csv tarefa8_tabela_hash/dados/pessoas_sem_duplicatas.csv
& $pythonTarefa -m tarefa8_tabela_hash comparar tarefa8_tabela_hash/exemplos/pessoas.csv
& $pythonTarefa -m unittest discover -s tarefa8_tabela_hash/tests -v
```

Em uma nova sessão, defina `$pythonTarefa` novamente.

### WSL (Ubuntu ou Debian)

Se precisar do Python ou de `venv`, execute `sudo apt update` e
`sudo apt install python3 python3-venv` dentro do WSL.

```bash
python3 -m venv tarefa8_tabela_hash/.venv-wsl
source tarefa8_tabela_hash/.venv-wsl/bin/activate
python -m pip install -r tarefa8_tabela_hash/requirements.txt
mkdir -p tarefa8_tabela_hash/dados
python -m tarefa8_tabela_hash deduplicar tarefa8_tabela_hash/exemplos/pessoas.csv tarefa8_tabela_hash/dados/pessoas_sem_duplicatas.csv
python -m tarefa8_tabela_hash comparar tarefa8_tabela_hash/exemplos/pessoas.csv
python -m unittest discover -s tarefa8_tabela_hash/tests -v
```

Em uma nova sessão, reative o ambiente com `source`.

## Dataset e uso

O exemplo [pessoas.csv](exemplos/pessoas.csv) é sintético. São 20 registros, dos
quais 16 têm CPFs distintos e 4 são duplicatas. Algumas duplicatas apresentam
CPF com pontuação ou cidade diferente. A primeira ocorrência é preservada.

O CSV usa UTF-8, vírgula como delimitador e cabeçalho. O campo padrão é `cpf`,
com 11 dígitos e pontuação opcional. Use `--chave id` para selecionar outra
coluna com números inteiros. A saída deve ter caminho diferente da entrada.
Se o destino já existir, a substituição acontece após o processamento completo.

| Opção | Uso |
| --- | --- |
| `--chave CAMPO` | Seleciona a coluna que identifica o registro. |
| `--capacidade N` | Define a capacidade inicial (32 por padrão). |
| `--hash NOME` | Escolhe `divisao`, `dobra`, `multiplicacao`, `meio_quadrado`, `extracao`, `raiz` ou `universal` para `deduplicar`. |
| `--metodo NOME` | Escolhe `aberto` (sondagem linear) ou `encadeado` (listas por endereço) para `deduplicar`. |

`comparar` executa todas as 14 combinações no mesmo CSV. Uma colisão é o
encontro com uma chave diferente durante a sondagem inicial de uma inserção,
inclusive quando a chave consultada já está na tabela. A métrica exclui a
redistribuição durante reorganizações. Na capacidade inicial 32, a função
universal com semente 8 obteve zero colisões neste exemplo. O resultado depende
das chaves, da capacidade e dos parâmetros da dispersão.

## Estrutura e API

- `tabela.py` implementa a lista indexada, a inserção, a busca, a remoção,
  a sondagem linear, o encadeamento exterior e a reorganização da tabela.
- `dispersao.py` reúne as funções e permite criar uma hash universal parametrizada.
- `deduplicacao.py` lê o CSV em fluxo, conserva as primeiras ocorrências e
  devolve um resumo das operações.
- `__main__.py` oferece os comandos `deduplicar` e `comparar`.

```python
from tarefa8_tabela_hash import TabelaHash
from tarefa8_tabela_hash.dispersao import divisao

tabela = TabelaHash(capacidade=8, funcao=divisao, metodo="encadeado")
tabela.inserir(17, "Ana")                 # True
tabela.inserir(17, "Ana atualizada")      # False, conserva "Ana"
assert tabela.buscar(17) == "Ana"
assert tabela.remover(17) == "Ana"
```

Uma função personalizada recebe `(chave, capacidade)` e retorna um inteiro
usado para calcular o endereço. Para atualizar o dado de uma chave existente,
use `substituir=True` em `inserir`. A busca e a remoção lançam `KeyError` se a
chave estiver ausente.

Com dispersão uniforme, a deduplicação tem custo esperado linear em relação
ao número de registros de tamanho limitado. Uma concentração extrema de
chaves no mesmo endereço pode levar a custo quadrático. O relatório detalha
o experimento e os testes de regressão.

## Entrega

- [Relatório de análise crítica](relatorio.pdf)
- [Folha de rosto](folha_de_rosto.pdf)
- [Repositório do trabalho](https://github.com/arturmelobrito/ufrj_estrutura_dados)

Para recompilar os PDFs com XeLaTeX, entre na pasta da tarefa e execute
`xelatex relatorio.tex` e `xelatex folha_de_rosto.tex`.
