---
name: analisar
description: Analisa os resultados de treino mais recentes em results/ e os relatórios em relatorios/, mostra os números agregados das sementes, interpreta o que mudou e escreve o próximo relatório numerado. Use depois que o usuário rodar um script de treino (oio.bat ...) ou quando pedir para analisar, resumir ou relatar resultados.
argument-hint: "[pasta em results/, ex.: results/multibase/v1]"
---

# /analisar: análise dos resultados após rodar os scripts

Objetivo: mostrar ao usuário o que o último treino produziu e registrar isso no padrão do projeto (relatório numerado em `relatorios/`, índice atualizado). Escreva tudo em português. Não altere nada em `results/`, `src/`, `config/` nem `data/`: esta skill só lê resultados e escreve documentação.

Argumento opcional: `$ARGUMENTS` (pasta do estudo). Sem argumento, use o estudo mais recente.

## 1. Descobrir o que há de novo

Rode, na raiz do repositório:

```
.venv\Scripts\python.exe .claude/skills/analisar/resumo.py $ARGUMENTS
```

O script lista os estudos de `results/` do mais novo para o mais antigo, diz quais já estão citados em algum relatório numerado e resume o estudo escolhido: ambiente do treino (GPU, sementes, duração, `finished_ok`), médias e desvios entre sementes, comparação entre políticas contra o ruído entre sementes e alertas automáticos.

Também rode `git status --short results/` e `git log -5 --stat -- results/` para saber se os resultados já foram commitados e qual commit os trouxe.

Procure a tarefa que gerou o estudo: `grep -l "status: aguardando-treino" tarefas/*/*-plano.md`, conferindo se a pasta de saída da seção "Treino" é a do estudo. Se achar, o **critério de leitura** desse plano é a pergunta principal da análise. Se não achar (estudo anterior às tarefas), siga sem ela.

Decida:

- **Há estudo sem relatório numerado** (ou com arquivos mais novos que o relatório que o cita): é o alvo da análise. Se houver mais de um, analise o mais recente e cite os outros no fim.
- **Nada novo**: diga isso numa frase, mostre o resumo do último relatório numerado (conclusões e próximos passos) e pare. Não escreva relatório novo.
- **`finished_ok` diferente de `true`, sementes faltando ou políticas faltando**: avise logo no início. Analise o que existe, deixando claro que está incompleto.

## 2. Ler o contexto antes de interpretar

1. O `RELATORIO.md` (e `RELATORIO_SEMENTES.md`, se houver) da pasta do estudo, gerado pelo script.
2. O último relatório numerado em `relatorios/` e o que trata do mesmo estudo ou da mesma pergunta. Procure a seção **"Critério de leitura"** ou **"Próximos passos"**: ela diz o que o treino deveria responder. A análise precisa responder a essa pergunta explicitamente.
3. O `config/<estudo>.json` usado e a ajuda do script (`scripts/<script>.py`), se precisar entender divisão, alvo ou políticas.
4. CSVs específicos que o script listou em "Outros CSVs" quando forem relevantes (custo, bases usadas, acertos por resolução, bootstrap pareado). Para contas extras, escreva scripts pandas no diretório de rascunho da sessão, nunca no repositório.

## 3. Regras de interpretação

- **Empate**: se a diferença entre políticas for menor ou igual ao maior desvio entre sementes, diga que empatam. Não declare vencedor com uma semente só.
- **Erro que importa**: em triagem, falsos negativos (doentes chamados de normais) pesam mais que acurácia ou F1. Mostre FN médio por semente ao lado da AUC.
- **Limiar**: o limiar é escolhido só na validação. Compare a sensibilidade da validação com a do teste; queda maior que 0,10 significa que o limiar não se transfere para a base nova.
- **Acaso e degeneração**: AUC perto de 0,5 ou especificidade perto de 0 indica que o modelo não aprendeu a tarefa naquela base, ou que há problema de rótulo. Investigue antes de concluir (o relatório 18 achou rótulos errados no REFUGE assim).
- **Confundimento**: no Gondar, a resolução está ligada ao rótulo (relatório 13). Desconfie de ganhos que podem vir da resolução e não do pré-processamento.
- **Custo**: se houver `custo_preprocessamento.csv`, relacione ganho com custo relativo ao COMMON. O equipamento-alvo é o Raspberry Pi 4 (2 GB).
- Separe **Observação** (número do arquivo), **Interpretação** (explicação plausível) e **Hipótese** (algo a testar), como em `relatorios/README.md`.
- Nunca tire conclusão clínica.

## 4. Mostrar ao usuário (sempre)

Na resposta do chat, em poucas linhas:

1. Qual estudo foi analisado, commit, GPU, sementes e duração.
2. Uma tabela curta com o principal: AUC (ou F1 macro) e FN por política, na base ou alvo principal.
3. Três a seis conclusões numeradas, começando pela resposta à pergunta do relatório anterior.
4. Alertas encontrados (treino incompleto, AUC de acaso, limiar que não se transfere, instabilidade).
5. Próximos passos sugeridos.

## 5. Registrar (quando houver resultado novo)

1. Crie `relatorios/NN_<tema_curto>.md`, com NN = último número + 1, no formato dos relatórios 18 e 19:
   - Título `# NN. <pergunta respondida>`.
   - Linha `**Data:** DD/MM/AAAA. <hardware>, sementes ..., \`oio.bat <comando>\`. Saídas em \`results/...\`.`
   - Seções curtas com tabelas (vírgula decimal, 3 casas para AUC, 1 casa para FN médio).
   - `## Conclusões` numeradas e `## Próximos passos`.
   - Curto: uma a duas telas. Os números completos ficam no `RELATORIO.md` do estudo.
2. Atualize a tabela de `relatorios/README.md`: acrescente a linha do novo relatório com **"Resultado mais recente:"** e retire esse rótulo da linha anterior.
3. Se o resultado mudar uma decisão ou responder uma pergunta aberta, atualize `relatorios/09_decisoes_e_perguntas_abertas.md` no formato `## Dnn. <decisão>` com **Estado**, **Motivo**/**Evidência** e **Condição para revisão**, datando a mudança. Não apague números antigos; explique a mudança.
4. Se houver tarefa ligada ao estudo, atualize o plano dela: `relatorio: relatorios/NN_<tema>.md` no cabeçalho, linhas **Treino** (commit dos resultados, duração, `finished_ok`) e **Análise** (relatório e resposta ao critério de leitura, em uma ou duas frases) no "Registro de execução", e `status: executado`.
5. Ao final, pergunte se o usuário quer commitar o relatório na branch `analise/pNN-relatorio-NN` (sem tarefa: `analise/relatorio-NN`) com a mensagem `docs(analise): relatorio NN <tema>` e abrir PR. Não commite sem confirmação.
