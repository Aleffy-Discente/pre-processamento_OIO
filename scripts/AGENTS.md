# AGENTS.md: scripts

Herda o `AGENTS.md` da raiz. Um `.py` por tarefa; `oio.py` é o despachante.

- O script só lê argumentos e chama `src/`. A lógica fica em `src/`.
- Comando novo: uma linha na `TABLE` de `oio.py` e uma linha na tabela "Como rodar" do `README.md`.
- Argumentos padrão: `--config` (JSON em `config/`), `--dados` (sobrepõe a pasta das bases), `--seeds`, `--policies`, `--epochs`, `--exigir-gpu` (falha se não houver CUDA). Treino aceita `--piloto` ou `--epochs 1` para conferir em minutos.
- Script de treino grava em `results/<base>/<estudo>_vN/`: `RELATORIO.md`, `ambiente_treino_*.json` (`src/training_environment.py`) e os CSVs. Recusa sobrescrever uma pasta existente sem opção explícita.
- `--help` em português, explicando cada opção.
