# Fontes, versões e rastreabilidade

## Referência principal

- **Repositório:** https://github.com/Aleffy-Discente/pre-processamento_OIO
- **Branch:** `main`.
- **Árvore consultada em 9 de dezembro de 2026:** `2f93523d29ffc62f6d5010509dc51b5c5289c3c3`.
- **Arquivos locais recebidos na conversa:** `gondar_resultados.zip`, `architectures.zip`, `gondar.zip`, `metadata.zip`. Os relatórios consolidados foram confrontados com arquivos publicados no GitHub.
- **Data do documento:** 9 de dezembro de 2026.

As fontes são **dados e código da própria pesquisa**. Este pacote não incorpora artigos externos como prova de eficácia dos filtros e não atribui validação clínica que não foi realizada.

## Links para código e configuração

Os links usam o commit de referência sempre que possível. Se o repositório mudar, eles continuarão apontando para a versão auditada.

- [Parâmetros de pré-processamento](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/config/experiment.json)
- [Definição das arquiteturas](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/config/architecture_comparison.json)
- [Parâmetros do treinamento Gondar](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/config/gondar_multiclass.json)
- [Decisões adaptativas](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/src/adaptive.py)
- [Comparação de políticas](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/src/architecture_compare.py)
- [Treinamento de três vistas](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/src/gondar_multiclass_train.py)
- [Cálculo das métricas e divisão do Gondar](https://github.com/Aleffy-Discente/pre-processamento_OIO/blob/2f93523d29ffc62f6d5010509dc51b5c5289c3c3/src/gondar_multiclass.py)

## Arquivos que comprovam os números divulgados

| Afirmação | Fonte no repositório |
| --- | --- |
| 3.844 imagens e distribuição por conjuntos | `results/gondar/multiclass_v1/dataset_counts.csv` |
| F1, acurácia e AUC por método e semente | `results/gondar/multiclass_v1/metrics_overall.csv` |
| Acertos, erros e sensibilidade por classe | `results/gondar/multiclass_v1/metrics_per_class.csv` |
| Comparações com intervalos de confiança | `results/gondar/multiclass_v1/paired_delta_bootstrap.csv` |
| Acertos por resolução e classe | `results/gondar/multiclass_v1/all_predictions.csv` cruzado com `data/metadata/gondar_multiclass_splits.csv` |
| 63,60% usando apenas resolução | `results/gondar/multiclass_v1/resolution_baseline.csv` |
| Épocas e dispositivo de treinamento | `results/gondar/multiclass_v1/seed_42/<POLICY>/training_history.csv` e `model_metadata.json` |
| Comparação de latência das arquiteturas | `results/gondar/architectures/exploration/benchmark_summary.csv` |
| Indicadores de qualidade e alterações artificiais | `results/gondar/paired/exploration/quality_checks.csv` |
| Partições e grupos de arquivos | `data/metadata/gondar_multiclass_splits.csv` e `.provenance.json` |

## Como reproduzir o alerta por resolução

Cruzar `all_predictions.csv` com `gondar_multiclass_splits.csv` pela coluna `image_id`; filtrar `split = test`; agrupar por `width`, `height`, `source_class` e `policy`; comparar `argmax` das colunas `score_normal`, `score_dr`, `score_glaucoma`, `score_amd` com `truth`. Os números citados em `05_resultados_dos_modelos.md` são de **577 imagens**, não de 3.844.

## Atualização necessária quando novos resultados chegarem

Registrar um novo commit, ambiente de execução, configuração, divisão, seeds e arquivos. Não apagar os resultados antigos. Se houver sementes 43 e 44, acrescentar um relatório com média e dispersão; não reescrever a documentação como se já estivessem presentes em 9 de dezembro.
