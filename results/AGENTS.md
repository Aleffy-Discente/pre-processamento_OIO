# AGENTS.md: results

Herda o `AGENTS.md` da raiz. Saídas geradas pelos scripts, em `results/<base>/<estudo>_vN/`.

- **Não edite à mão** nada aqui, nem o `RELATORIO.md`. Número errado se corrige no script e se gera de novo, numa versão nova.
- Nunca sobrescreva nem apague uma versão anterior: ela é a evidência citada nos relatórios.
- Cada estudo tem `RELATORIO.md` e `ambiente_treino_*.json`. Sem `finished_ok: true`, o resultado é parcial.
- Os resultados são commitados pelo humano, separados do código ("resultados do treino").
- Figuras com imagens clínicas não entram no Git: acrescente-as ao `.gitignore`.
- Para ler: `/analisar` ou pandas num script de rascunho. Não abra `all_predictions.csv` inteiro.
