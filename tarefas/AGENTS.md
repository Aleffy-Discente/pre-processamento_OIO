# AGENTS.md: tarefas

Herda o `AGENTS.md` da raiz. Uma pasta por tarefa, com o plano e os registros datados. Liste com `ls tarefas/`.

## Estrutura e nomes

```
tarefas/
  PNN-<trilha>-<slug>/          ex.: P01-estudo-glaucoma-airogs
    prompt.md                   opcional: o pedido original, quando for longo
    AAAA-MM-DD-plano.md         plano (a partir de TEMPLATE-plano.md)
    AAAA-MM-DD-revisao.md       correção pedida depois da execução
  TEMPLATE-plano.md
```

- `NN` é sequencial (`P01`, `P02`...) e nunca reaproveitado, nem de tarefa abandonada.
- `<slug>`: o que a tarefa faz, em português, minúsculas, sem acentos, com hífens.
- Dois registros do mesmo tipo no mesmo dia: `-2`, `-3`. Nunca sobrescreva um registro.

| Trilha | Quando usar |
|---|---|
| `estudo` | experimento novo ou versão nova (`src` + `scripts` + `config` + `tests`), termina com treino e `/analisar` |
| `analise` | análise extra de resultados existentes, sem treino novo |
| `codigo` | refatoração, ferramentas, correção de bug, CLI |
| `embarcado` | Raspberry Pi, exportação ONNX/TFLite, benchmark |
| `docs` | apresentação, documentação, organização |

## Ciclo do plano

`rascunho` → `aprovado` → `em-execucao` → `aguardando-treino` (só `estudo`) → `executado` | `abandonado`

- **Rascunho:** escrito por `/planejar`. Nada fora do plano é alterado.
- **Aprovado:** só quando o humano diz "aprovado" na conversa; o agente preenche `aprovado_por: <nome>, AAAA-MM-DD`.
- **Plano aprovado é contrato.** Mudança depois disso: anote o desvio no registro de execução e peça nova aprovação.
- **Aguardando treino:** código pronto, testes passando, comando entregue ao humano.
- **Executado:** `/analisar` preencheu o relatório gerado e a resposta ao critério de leitura.

## Regras

- O registro de execução é rascunho; o documento oficial é o relatório numerado em `relatorios/`.
- Não use registros de outras tarefas como requisito: podem estar errados. Regras vêm dos `AGENTS.md` e dos relatórios.
- Regra que vale além de uma tarefa vai para o `AGENTS.md` da pasta, não fica só no plano.
