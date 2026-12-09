# Atualização experimental OIO+

Base do pacote: `Aleffy-Discente/pre-processamento_OIO`, árvore `main` `b19d556be75701ebc66b4afc930b474924f95322`, consultada em 09/12/2026.

## Instalação

Extraia o conteúdo do ZIP **dentro da raiz do repositório**. Aceite substituir `src/quality.py` e `src/benchmark.py`. Nenhum dado, notebook, `.git`, `README.md`, `.gitignore` ou `config/experiment.json` é substituído. Se você alterou localmente os dois arquivos substituídos, salve uma cópia antes.

A atualização depende das bibliotecas já listadas em `requirements.txt`. Instale as dependências se necessário usando `python -m pip install -r requirements.txt` no ambiente virtual do projeto.

### Windows

Execute `scripts/executar_experimento.bat` para a amostra inicial de oito imagens e o benchmark. Depois, `scripts/executar_completo.bat` faz a exploração completa.

### Raspberry Pi 4 ou Linux

Execute `bash scripts/executar_experimento.sh` ou `bash scripts/executar_completo.sh`, respectivamente.

### Verificação reservada, somente após definir os parâmetros

```bash
python scripts/run_paired.py --subset check --max-images 0
```

## Onde consultar os resultados

Em `results/gondar/paired/exploration/RELATORIO.md` você encontrará um resumo, e em `triagem_tecnica.csv`, a classificação técnica preliminar das políticas. `comparison.csv` contém SSIM, MAE, PSNR, ganho de recuperação, cobertura e mudança de geometria por degradação. `quality_checks.csv` e `thresholds_for_review.csv` ajudam a revisar indicadores heurísticos. `benchmark_summary.csv` mostra mediana, p95, RAM e sensores disponíveis. A pasta `figures/` contém exemplos visuais locais quando a opção `--preview` é usada.

A função de triagem técnica não comprova preservação de lesões ou melhora diagnóstica. Não existe treinamento de modelos, captura de câmera nem classificação neste pacote. Não é possível determinar o método clínico vencedor somente com dados sintéticos.

Leia `docs/COMO_TESTAR.md` antes de alterar parâmetros. A versão instalada deve continuar compatível com os notebooks 01 a 08, mas seus resultados precisam ser reexecutados após a mudança de geometria e da função de degradação.
