# AGENTS.md: relatorios

Herda o `AGENTS.md` da raiz. Relatórios numerados para a equipe; índice e estado atual em `README.md`.

- Relatório novo: `NN_<tema>.md`, com NN = último + 1. Gerado por `/analisar` depois de um treino.
- Cabeçalho: `**Data:** DD/MM/AAAA. <hardware>, sementes ..., \`oio.bat <comando>\`. Saídas em \`results/...\`.`. Termina com `## Conclusões` numeradas e `## Próximos passos`.
- Curto: uma a duas telas. Os números completos ficam no `RELATORIO.md` do estudo.
- Texto com acentos, vírgula decimal (AUC com 3 casas, FN médio com 1) e as marcas Observação, Interpretação e Hipótese.
- Não substitua números antigos: acrescente uma seção datada e explique a mudança.
- Relatório novo: linha no `README.md`, com o rótulo "Resultado mais recente" movido para ele.
- Decisões em `09_decisoes_e_perguntas_abertas.md` (`## Dnn.` com Estado, Evidência e Condição para revisão).
- `apresentacao/`: roteiros e slides, um par por data (`roteiro_de_fala-DD-MM.md`, `slides DD-MM.pptx`).
