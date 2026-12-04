# Tarefa 06 — Árvore Binária de Busca

[Enunciado da tarefa (PDF)](Tarefa%2006%20-%20Arvore%20Binaria%20de%20Busca.pdf)

A tarefa implementa uma ABB com inserção, busca, remoção e percursos. A aplicação
usa uma ABB balanceada do tipo AVL para cada índice de um arquivo de pessoas. A
busca descobre a linha pela árvore e lê o registro diretamente do TXT.

## Preparação

Execute os comandos na raiz do repositório. Use Python 3.10 ou superior.
O `requirements.txt` registra que a tarefa usa a biblioteca padrão.

### Windows (PowerShell)

Instale o [Python para Windows](https://www.python.org/downloads/windows/) se
precisar do comando `py`.

```powershell
py -3 -m venv tarefa6_arvore_binaria_busca/.venv-win
$pythonTarefa = ".\tarefa6_arvore_binaria_busca\.venv-win\Scripts\python.exe"
& $pythonTarefa -m pip install -r tarefa6_arvore_binaria_busca/requirements.txt
New-Item -ItemType Directory -Force tarefa6_arvore_binaria_busca/dados | Out-Null
& $pythonTarefa -m tarefa6_arvore_binaria_busca tarefa6_arvore_binaria_busca/dados/pessoas.txt
```

Em uma nova sessão, repita a linha que define `$pythonTarefa`.

### WSL (Ubuntu ou Debian)

Se precisar do Python ou de `venv`, execute `sudo apt update` e
`sudo apt install python3 python3-venv` dentro do WSL.

```bash
python3 -m venv tarefa6_arvore_binaria_busca/.venv-wsl
source tarefa6_arvore_binaria_busca/.venv-wsl/bin/activate
python -m pip install -r tarefa6_arvore_binaria_busca/requirements.txt
mkdir -p tarefa6_arvore_binaria_busca/dados
python -m tarefa6_arvore_binaria_busca tarefa6_arvore_binaria_busca/dados/pessoas.txt
```

Em uma nova sessão, reative o ambiente com `source`.

## Exemplo de uso

Execute estas linhas no prompt `índice>` de uma base nova.

```text
importar tarefa6_arvore_binaria_busca/exemplos/pessoas.csv
inserir 00000000080 2003-05-27 "João Costa"
buscar cpf 00000000042
indexar nome
buscar nome "Ana Silva"
indexar nascimento
buscar nascimento 2001-07-20
remover 00000000017
exportar nome tarefa6_arvore_binaria_busca/dados/ordenado_por_nome.csv
sair
```

O exemplo mostra duas pessoas com o mesmo nome e duas com a mesma data. Ao
reabrir o mesmo TXT, os índices criados continuam disponíveis.

| Comando | Operação |
| --- | --- |
| `inserir CPF AAAA-MM-DD NOME` | Acrescenta o registro ao fim do TXT e imprime a linha. |
| `importar ARQUIVO.csv` | Acrescenta registros de um CSV com cabeçalho `cpf,nome,nascimento`. |
| `indexar CAMPO` | Cria um índice para `cpf`, `nome` ou `nascimento`. |
| `indices` | Lista os índices disponíveis. O de CPF é criado junto com a base. |
| `buscar CAMPO VALOR` | Mostra a linha, o CPF, o nome e a data de todos os registros ativos com a chave. |
| `remover CPF` | Marca a linha como removida e retira a chave dos índices. |
| `exportar CAMPO ARQUIVO.csv` | Cria um CSV ordenado pelo índice do campo. Escolha um caminho novo. |
| `reindexar` | Reconstrói os índices e compacta o diário. |
| `sair` | Fecha a base. |

Use aspas em caminhos com espaços. O CPF tem 11 dígitos, incluindo zeros
iniciais. A data segue o formato `AAAA-MM-DD`. O nome admite até 120 bytes
em UTF-8 e usa `|` como delimitador reservado do TXT. A busca por nome ignora
diferenças de maiúsculas e minúsculas, preservando os acentos. Em chaves
repetidas, os resultados seguem a ordem das linhas. Se a importação encontrar
uma linha inválida, as linhas anteriores já importadas permanecem na base.

## Estrutura e persistência

- `arvore.py` implementa `ArvoreBinariaBusca` e `No`. O construtor recebe um
  iterável de pares `(chave, registro)`. A ABB oferece `inserir`, `buscar`,
  `remover`, `limpar`, `intervalo`, `pre_ordem`, `em_ordem`, `pos_ordem`,
  `em_largura` e `em_profundidade`. Em profundidade, use `pre` (padrão),
  `simetrica` ou `pos`. Para ativar rotações AVL, use `balancear=True`.
- `registros.py` define o TXT de linhas fixas de 146 bytes, no formato
  `ativo|cpf|nome|nascimento`, com LF ao fim de cada linha. O nome recebe
  preenchimento em bytes, inclusive quando contém acentos. A linha é
  numerada a partir de 1. A marca de remoção preserva todas as posições.
- `arquivo.py` mantém uma AVL por campo, ordenada por `(valor, linha)`.
  Os índices guardam as chaves e posições. O restante do registro é lido
  sob demanda por `seek((linha - 1) * 146)`. O diário
  `pessoas.txt.indices.jsonl` guarda a configuração e as entradas
  necessárias para reconstruir as árvores. O arquivo `pessoas.txt.lock`
  coordena sessões da base.
- `__main__.py` oferece a interface de terminal. Em Python, abra
  `ArquivoIndexado(caminho)` em um bloco `with`.

O anexo ao TXT e a escrita da marca de remoção têm custo constante com linhas
fixas. Uma consulta com `k` resultados usa `O(log n + k)` tempo no índice AVL e
faz `k` leituras diretas. A abertura normal restaura os índices pelo diário. A
reconstrução, a importação e a exportação percorrem os registros em fluxo. O
consumo de memória cresce com a quantidade de chaves mantidas nos índices. Após
uma interrupção, reabra a base para que o diário seja conferido e, se
necessário, reconstruído. Manter o diário junto ao TXT preserva a configuração
de índices adicionais.

## Testes

**Windows (PowerShell)**

```powershell
& $pythonTarefa -m unittest discover -s tarefa6_arvore_binaria_busca/tests -v
```

**WSL**

```bash
python -m unittest discover -s tarefa6_arvore_binaria_busca/tests -v
```

A bateria cobre os percursos, a remoção de nós, as invariantes AVL, posições
fixas, chaves repetidas, persistência, recuperação e o terminal.

## Entrega

- [Relatório de análise crítica](relatorio.pdf)
- [Folha de rosto](folha_de_rosto.pdf)
- [Repositório do trabalho](https://github.com/arturmelobrito/ufrj_estrutura_dados)

Os PDFs podem ser recompilados a partir de `relatorio.tex` e
`folha_de_rosto.tex` com XeLaTeX. Execute os comandos da pasta da tarefa.

```text
xelatex relatorio.tex
xelatex folha_de_rosto.tex
```
