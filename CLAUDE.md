# CLAUDE.md: pre-processamento_OIO

As regras do projeto estão no `AGENTS.md` da raiz, importado abaixo. Este arquivo só acrescenta o que é específico do Claude Code.

@AGENTS.md

## Regras locais por pasta

Antes de criar ou alterar arquivos em `src/`, `scripts/`, `config/`, `results/`, `data/`, `relatorios/`, `docs/` ou `tarefas/`, leia o `AGENTS.md` daquela pasta. São curtos.

## Comandos

```
oio.bat ajuda                                        # lista os comandos
oio.bat testes                                       # todos os testes
.venv\Scripts\python.exe -m unittest tests.test_X    # um arquivo (prefira)
.venv\Scripts\python.exe .claude/skills/analisar/resumo.py --listar   # estudos e quais já têm relatório
```

## Economia de contexto

- Relatórios longos: leia a seção necessária, não o arquivo inteiro. Comece por `relatorios/README.md` e pelos relatórios 18 e 19.
- Não leia registros de outras pastas de `tarefas/` como contexto, salvo pedido: podem estar errados.
- Não abra `all_predictions.csv` nem `predictions.csv` inteiros; use pandas num script no diretório de rascunho.
- Busca ampla no repositório: use um subagente e traga só a conclusão.

## Limites

- Commit, push e PR só com pedido explícito. Nunca push direto em `main`, force push ou merge.
- "Aprovado" vale só quando o humano escreve isso sobre aquele plano na conversa; não deduza aprovação.
