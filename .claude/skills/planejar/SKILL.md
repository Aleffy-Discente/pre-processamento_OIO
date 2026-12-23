---
name: planejar
description: Escreve o plano de uma tarefa em tarefas/PNN-<trilha>-<slug>/AAAA-MM-DD-plano.md para o humano aprovar antes de qualquer implementação. Use quando pedirem um estudo novo, um script, uma mudança de código, config ou teste, ou quando pedirem para planejar ou detalhar como fazer algo.
argument-hint: "<descrição da tarefa ou PNN existente>"
---

# /planejar

Entrada: `$ARGUMENTS` (descrição da tarefa, ou o ID `PNN` de uma tarefa existente para revisar o plano).

Modo de planejamento: você lê o repositório e escreve **um único arquivo**, o plano. Nada de código, config, teste, relatório ou commit. As regras de pasta, nomes e status estão em `tarefas/AGENTS.md`.

## Passos

1. **Entender o pedido.** Se a descrição for ambígua a ponto de mudar o escopo (qual base, quais políticas, o que conta como sucesso), pergunte antes de escrever. Pronto quando a pergunta da tarefa couber em uma frase.
2. **Definir a pasta.**
   - Com `PNN` existente: abra o plano mais recente dela. Se estiver `rascunho`, revise o mesmo arquivo. Se já tiver passado de `rascunho`, crie um plano novo datado (`-2` se for no mesmo dia).
   - Sem pasta: escolha a trilha (`tarefas/AGENTS.md`) e crie `tarefas/PNN-<trilha>-<slug>/`, com NN = maior número já usado + 1.
   - Pedido longo do humano: copie-o para `prompt.md` na pasta.

   Pronto quando o caminho do plano estiver definido.
3. **Ler o contexto mínimo.**
   - O `AGENTS.md` de cada pasta que a tarefa vai tocar.
   - O relatório mais recente sobre o mesmo tema e suas seções "Próximos passos" e "Critério de leitura".
   - As decisões pertinentes em `relatorios/09_decisoes_e_perguntas_abertas.md`.
   - O código existente que será reutilizado: procure antes de propor função nova.

   Pronto quando cada arquivo do escopo tiver sido aberto ou procurado.
4. **Escrever o plano** a partir de `tarefas/TEMPLATE-plano.md`, com `status: rascunho` e `aprovado_por:` vazio. Pronto quando:
   - todo passo diz quem executa e termina numa verificação observável (comando, teste, arquivo, contagem);
   - todo arquivo que a execução vai criar ou alterar está no escopo;
   - em `estudo`, há critério de leitura ("se X, então Y") e a seção Treino tem comando, tempo estimado e pasta de saída `_vN` nova;
   - nenhum passo toca a impressão digital v1 ou outra regra inviolável (o que conflitar vai em "Fora do escopo", com o motivo);
   - pendência sem decisão aparece com opções e um comportamento provisório, sem ser decidida;
   - regra que vale além da tarefa aparece em "Pendências" como proposta para o `AGENTS.md` da pasta.
5. **Entregar para revisão.** Mostre no chat o caminho do plano, um resumo de 3 a 5 linhas (escopo, critério de leitura, comando de treino) e as dúvidas abertas. Termine dizendo que o próximo passo é o humano responder "aprovado" ou pedir ajustes. Não execute nada.
