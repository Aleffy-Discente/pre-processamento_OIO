# OIO+: estudo do efeito do pre-processamento no desempenho dos modelos

Este patch e **aditivo**. Extraia o ZIP diretamente na raiz do repositorio `pre-processamento_OIO`, **por cima da atualizacao anterior de arquiteturas**. Nao apague `data/`, `.git/`, `results/`, `notebooks/` ou os arquivos de configuracao existentes.

## Antes de comecar

O `architectures.zip` enviado contem metricas sinteticas e `labels_template.csv` com **rotulos vazios**. Ainda nao contem modelos treinados nem identificadores de pacientes suficientes para medir sensibilidade diagnostica. Este pacote **nao atribui diagnosticos automaticamente**. Voce precisara de imagens e rotulos confirmados para RD, glaucoma e DMRI.

## Passo 1. Criar tabela para anotacao

No Windows, na raiz do repositorio:

```powershell
.\scripts\gerar_template_diagnostico.bat
```

O comando cria `data/metadata/diagnostic_manifest_template.csv` a partir do `manifest.csv`, sem modificar os originais. Copie para `data/metadata/diagnostic_manifest.csv` e preencha nas linhas anotadas as colunas `patient_id`, `split`, `confirmed_dr`, `confirmed_glaucoma`, `confirmed_amd` e `annotation_source`. **Nao use a pasta `normal` como prova de ausencia de outras doencas.** `0` so para ausencia confirmada, `1` para presenca confirmada; vazio significa desconhecido. O mesmo paciente nao pode participar de mais de um split.

## Passo 2. Conferir os dados, sem treinar

```powershell
.\scripts\treinar_diagnostico.bat --auditar
```

Se faltar identificador ou rotulo, o programa explica o erro e para. E correto parar antes de produzir uma conclusao enganosa.

## Passo 3. Treinar no PC

Instale as dependencias na `.venv` do PC, de preferencia com Python 3.11 ou 3.12:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-diagnostico.txt
```

O padrao treina MobileNetV3-Small para as tres doencas e as tres politicas `COMMON`, `HYBRID` e `ALWAYS3` com os mesmos pacientes, divisao, parametros e sementes. Pesos ImageNet podem precisar ser baixados na primeira execucao. **Nao treine no Raspberry Pi 4 de 2 GB.**

```powershell
.\scripts\treinar_diagnostico.bat
```

Para um piloto menor:

```powershell
.\scripts\treinar_diagnostico.bat --profiles dr --policies HYBRID ALWAYS3 --seeds 42
```

Para comparar sensibilidade a inicializacao, rode varias sementes usando `--seeds 42 43 44`. Os modelos sao treinados de forma independente para cada politica. Consulte `docs/ESTUDO_DIAGNOSTICO.md` para o protocolo antes de interpretar os resultados.

## Passo 4. Ler os resultados

- `results/diagnostic_study/seed_42/dr/HYBRID/model_state.pt`: pesos do modelo treinado, nao TFLite.
- `results/diagnostic_study/seed_42/dr/HYBRID/training_history.csv`: curvas de aprendizagem.
- `results/diagnostic_study/seed_42/all_predictions.csv`: scores pareados, validation e test.
- `results/diagnostic_study/seed_42/diagnostic_metrics.csv`: sensibilidade, especificidade, F1, F2, AUC e intervalos.
- `results/diagnostic_study/seed_42/paired_diagnostic_delta_ci.csv`: diferenca entre metodos para os mesmos pacientes.
- `results/diagnostic_study/seed_42/RELATORIO.md`: resumo.
- `results/diagnostic_study/comparison_across_seeds.csv`: variacao entre sementes.

`diagnostic_metrics.csv` depende da avaliacao ja existente no repositorio, introduzida no pacote anterior. Nenhuma metrica de pixels decide sozinha o vencedor.

## Alternativa: ja possui modelos e scores?

Nao precisa retreinar. Use o avaliador de CSV sem PyTorch:

```powershell
python scripts\avaliar_diagnostico_pareado.py --predicoes caminho\predictions.csv
```

Para modelos TFLite ja treinados, permanece disponivel o script anterior `scripts/gerar_predicoes_tflite.py`. Os modelos devem ter recebido o mesmo pre-processamento durante treino e inferencia.

**Importante:** estes scripts nao fazem validacao clinica, nao autorizam uso assistencial e nao medem inferencia embarcada. O benchmark completo no Pi 4 e uma etapa separada.
