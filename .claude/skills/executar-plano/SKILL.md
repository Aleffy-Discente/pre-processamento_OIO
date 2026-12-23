---
name: executar-plano
description: Executa, passo a passo, um plano de tarefas/ que o humano aprovou, só nos arquivos do escopo do plano. Use quando o humano disser "aprovado" para um plano escrito por /planejar, ou pedir para executar uma tarefa PNN aprovada.
argument-hint: "<PNN ou caminho do plano>"
---

# /executar-plano

Entrada: `$ARGUMENTS` (ID `PNN` ou caminho do plano). Sem argumento, use o plano apresentado por último nesta conversa.

O plano é o **contrato**: implemente os passos na ordem e crie ou altere só os arquivos do escopo dele.

## Passos

1. **Conferir a aprovação.** Abra o plano mais recente da pasta `tarefas/PNN-*`.
   - `status: aprovado` e `aprovado_por` preenchido: siga.
   - `status: rascunho` e o humano escreveu nesta conversa que aprova **este** plano: preencha `aprovado_por: <nome do humano>, AAAA-MM-DD` e `status: aprovado`, e siga.
   - Qualquer outro caso: pare e peça a aprovação. Não deduza aprovação de "pode fazer" dito antes do plano existir.
2. **Preparar.** `git status` limpo (se não, pergunte o que fazer com as mudanças). Crie a branch do plano a partir de `main` atualizada (`git switch -c <branch> origin/main`) ou entre nela se já existir. Mude o status para `em-execucao`.
3. **Executar cada passo.** Implemente, rode a verificação do passo, marque `[x]` e anote o resultado em "Registro de execução". Prefira rodar só o teste afetado (`.venv\Scripts\python.exe -m unittest tests.test_X`).

   **Desvio** é: precisar de arquivo fora do escopo, o passo não funcionar como descrito, a verificação falhar duas vezes ou surgir uma decisão em aberto. No desvio, pare, descreva-o no registro e peça orientação. Retome quando o humano ajustar o plano.
4. **Verificação final.** Rode `oio.bat testes` e o que a seção 7 do plano pedir (ex.: piloto curto, `--help`). Anote os resultados.
5. **Fechar.**
   - Trilha `estudo`: status `aguardando-treino`. Entregue ao humano o comando de treino da seção 5, o tempo estimado e a pasta de saída. Quando os resultados chegarem, `/analisar` fecha a tarefa.
   - Outras trilhas: status `executado`.
   - Informe o que mudou, como verificar e o que ficou em aberto. Pergunte se o humano quer commit (Conventional Commits, `Tarefa: PNN` no corpo) e PR. Não commite, não faça push nem abra PR sem pedido.
