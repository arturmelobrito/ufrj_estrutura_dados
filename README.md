# Estruturas de Dados — UFRJ

Este repositório reúne as atividades de programação da disciplina MAE014 — Tópicos em Ciência de Dados B: Estruturas de Dados e seus Algoritmos, da UFRJ. As soluções são implementadas em Python e organizadas por tarefa.

## Organização

| Pasta | Conteúdo |
| --- | --- |
| [`tarefa5_estruturas_lineares/`](tarefa5_estruturas_lineares/README.md) | Listas encadeadas, fila e deque. As aplicações incluem um índice invertido de palavras, um editor de figuras e um simulador da fila do bandejão. |
| [`tarefa6_arvore_binaria_busca/`](tarefa6_arvore_binaria_busca/README.md) | Árvore binária de busca e uma aplicação de indexação de registros por CPF, nome e data de nascimento. |
| [`tarefa8_tabela_hash/`](tarefa8_tabela_hash/README.md) | Tabela hash com funções de dispersão configuráveis e deduplicação de registros CSV. |
| [`tarefa9_ordenacao/`](tarefa9_ordenacao/README.md) | Ordenação externa de CSV por MergeSort, com blocos temporários e intercalação em disco. |
| [`tarefa10_grafos/`](tarefa10_grafos/README.md) | Grafos, dígrafos, multigrafos e hipergrafos, com percursos, menor caminho e comparação de representações. |

Cada tarefa tem seu próprio enunciado em PDF, com link no respectivo README. Os módulos Python ficam na pasta principal da tarefa e os testes automatizados ficam em `tests/`. Os arquivos de entrada para demonstração ficam em `exemplos/` quando a tarefa usa dados de exemplo. O `requirements.txt` registra as dependências, e o `relatorio.pdf` descreve a implementação e os resultados.

Para executar uma atividade, siga o README da tarefa. Ele contém os comandos de preparação para Windows e WSL, exemplos de uso e instruções para rodar os testes.
