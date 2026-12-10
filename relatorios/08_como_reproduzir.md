# Reproduzir, localizar e compartilhar os experimentos

## Repositório de referência

Projeto: `https://github.com/Aleffy-Discente/pre-processamento_OIO`.

Estado revisado: árvore de `main` de **9 de dezembro de 2026**, identificada por `2f93523d29ffc62f6d5010509dc51b5c5289c3c3`. Antes de reproduzir, confira se os arquivos e o commit ainda correspondem ao que foi analisado. Os resultados podem mudar em commits posteriores.

## Arquivos de código importantes

| Finalidade | Caminho |
| --- | --- |
| Filtros e decisões comuns e específicas | `src/adaptive.py` |
| Preparação geométrica e indicadores de qualidade | `src/quality.py` |
| Operações fotométricas | `src/preprocessing.py` |
| Políticas COMMON, HYBRID, ALWAYS3 etc. | `src/architecture_compare.py` |
| Experimento de qualidade visual e custo | `src/paired_experiment.py`, `src/benchmark.py` |
| Manifesto e avaliação multiclasse | `src/gondar_multiclass.py` |
| Treino, cache e inferência das três vistas | `src/gondar_multiclass_train.py` |
| Configurações de filtros | `config/experiment.json` |
| Configurações das arquiteturas | `config/architecture_comparison.json` |
| Configurações de classificação | `config/gondar_multiclass.json` |
| Divisão congelada do Gondar | `data/metadata/gondar_multiclass_splits.csv` |
| Proveniência da divisão | `data/metadata/gondar_multiclass_splits.provenance.json` |

## Onde estão os resultados

| Etapa | Pasta |
| --- | --- |
| Exploração fotométrica antiga | `results/gondar/paired/exploration/` |
| Comparação de arquiteturas, imagens e tempo | `results/gondar/architectures/exploration/` |
| Classificação exploratória com IA | `results/gondar/multiclass_v1/` |
| Resultados por semente e política | `results/gondar/multiclass_v1/seed_42/<POLICY>/` |
| Piloto de funcionamento | `results/gondar/multiclass_v1/pilot/` |

Para obter uma comparação completa, consultar `metrics_overall.csv`, `metrics_per_class.csv`, `confusion_matrices.csv`, `paired_delta_bootstrap.csv`, `all_predictions.csv`, `resolution_baseline.csv`, `dataset_counts.csv` e os históricos e metadados por modelo.

## Comandos de Windows PowerShell

Na raiz do repositório e com ambiente virtual ativo:

```powershell
.\scripts\auditar_gondar_multiclasse.bat
```

Treino completo para as três sementes, **se necessário e após conferir os arquivos já existentes**:

```powershell
.\scripts\treinar_gondar_multiclasse.bat --seeds 42 43 44
```

Para recalcular tabelas **sem treinar** e somente quando existirem as previsões completas correspondentes:

```powershell
python .\scripts\gondar_multiclasse.py --somente-comparar --seeds 42 43 44
```

Se só existir a semente 42, use `--seeds 42`. O código de comparação exige arquivos `predictions.csv` de todas as políticas indicadas para cada semente.

## GPU de treinamento

O código aceita CUDA quando o PyTorch o reconhece. Conferir:

```powershell
nvidia-smi
python -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
```

O histórico publicado da semente 42 registra `training_device: cpu`. O fato de o notebook ter RTX 4050 de 6 GB **não comprova** que CUDA estava ativo. Testes futuros devem registrar dispositivo, versão de driver e consumo de memória.

## Cuidado antes de executar de novo

- Não usar `--sobrescrever` sem necessidade. O código tenta reaproveitar resultados compatíveis com a configuração, o código de pré-processamento e a divisão dos dados.
- Não substituir a divisão de teste para melhorar a pontuação. Criar um estudo novo com protocolo documentado quando houver mudança de dados.
- Não confundir o piloto de duas épocas e poucos exemplos com o treinamento completo.
- O `.gitignore` original ignora `results/` e `data/metadata/`. Os resultados foram disponibilizados no GitHub por uma inclusão explícita. Não assumir que todo `git add .` publicará novos relatórios.
- Evitar publicar retinografias ou dados pessoais sem autorização e registrar as licenças das bases.

## Para outra pessoa continuar o projeto

Ler `README.md` desta pasta, `05_resultados_dos_modelos.md`, `06_limitacoes_e_riscos.md` e `07_plano_de_melhoria.md`. Depois verificar os CSVs e o commit. A descrição desta pasta é um estado datado, não substitui conferir o repositório atual.
