# Protocolo: comparacao de arquiteturas OIO+

## Objetivo

Responder se uma etapa comum com tres filtros especificos condicionais melhora o desempenho para RD, glaucoma e DMRI em comparacao com gerar sempre tres versoes especificas. Hardware de referencia: **Raspberry Pi 4 Model B com 2 GB de RAM**. A proposta academica citava Raspberry Pi 5, mas o equipamento efetivamente disponivel e o Pi 4.

O pacote **nao comprova desempenho clinico** sem rotulos por doenca e modelos treinados para cada arquitetura. As imagens do Gondar permitem explorar comportamento dos algoritmos e robustez a degradacoes sinteticas, mas nao validar triagem.

## Politicas

| Codigo | Etapa comum | Perfil de cada doenca | Proposito |
| --- | --- | --- | --- |
| GEOMETRY | Preparacao E01 | Nenhum | Referencia sem realce |
| COMMON | E05, executada uma vez | Nenhum | Hipotese totalmente compartilhada |
| HYBRID | E05, executada uma vez | Condicional aos indicadores | Hipotese central |
| ALWAYS3 | E05, executada uma vez | CLAHE RD, CLAHE glaucoma e RGB DMRI fixos | Tres imagens especificas, comparacao justa |
| ALWAYS3_REDUNDANT | E05, repetida tres vezes | Os mesmos tres perfis fixos | Testar apenas redundancia, saidas devem ser identicas |
| LEGACY_FIXED | E03 com etapa comum fixa | Tres perfis fixos | Controle historico, **nao** comparacao isolada |

HYBRID e ALWAYS3 recebem a mesma saida da etapa comum e os mesmos parametros dos filtros. A unica diferenca e a regra que ativa os filtros especificos. Quando a identificacao do campo retiniano e incerta, o algoritmo original bloqueia as correcoes especificas inclusive em ALWAYS3. O CSV `quality_decisions.csv` e a coluna `specific_applied` tornam isso visivel.

`GEOMETRY` ainda calcula as metricas de qualidade da rotina E01, mesmo sem aplicar realces, portanto seu tempo nao equivale apenas ao redimensionamento.

`ALWAYS3` nao equivale a "tres imagens clinicamente melhores". Equivale a aplicar sempre os tres perfis atuais quando a mascara e considerada confiavel. A eficacia desses perfis precisa ser testada.

## Metricas e o que cada uma mede

### Experimento de processamento

- `restoration_gain`: reducao do MAE RGB em relacao a referencia anterior a degradacao sintetica. Um valor positivo e melhor para fidelidade de pixels, **nao necessariamente** para deteccao de lesoes.
- `stability_ssim`: SSIM entre a saida degradada e a saida sem degradacao da **mesma politica**. Pode favorecer filtros que escondem estruturas. E apenas descritivo.
- `original_change_mae`: alteracao fotometrica causada pelo metodo na imagem nao degradada, em geometria alinhada. Nao usa a mudanca geometrica como alteracao de cor.
- `coverage` e `aligned`: proporcao valida no enquadramento comum; abaixo de 0,8, a comparacao da entrada nao e usada para MAE e SSIM.
- `specific_applied`: fracao de imagens em que cada perfil realmente aplicou uma transformacao.
- `p50_ms`, `p95_ms`, `rss_peak_mib`, `rss_delta_mib`: custo para produzir as tres entradas normalizadas para IA, sem leitura de disco, camera ou inferencia.

Os 3 niveis de uma imagem sintetica continuam sendo a mesma imagem de origem. `paired_comparisons_ci.csv` agrega por `image_id` antes do bootstrap. Os intervalos usam as imagens de origem como unidade amostral, nunca cada degradacao como paciente distinto.

A metricas sinteticas nao sao combinadas em um ranking geral. Os graficos de SSIM, MAE e PSNR nao representam preservacao de lesoes ou capacidade diagnóstica.

### Avaliacao diagnostica, quando houver modelos

Resultados por **doenca** e arquitetura: sensibilidade, especificidade, precisao, F1, F2, AUC ROC, average precision, matriz de confusao e intervalos de confianca por paciente. O limiar de decisao e escolhido na VALIDACAO, sujeito a especificidade minima configuravel. O TESTE nao escolhe limiares.

Metas do COMPET: sensibilidade >= 0,90 e F1 >= 0,85 para cada uma das tres doencas. Os valores sao metas, nao certificados clinicos. O modulo usa um minimo operacional de 10 positivos e 10 negativos por divisao, que **nao** assegura poder estatistico suficiente.

`paired_diagnostic_delta_ci.csv` compara metricas dos dois metodos **nas mesmas imagens e nos mesmos pacientes**. A diferenca so sera interpretavel se os modelos forem treinados com o mesmo orcamento, a mesma divisao, sementes comparaveis e dados rotulados adequados a cada doenca. O codigo rejeita comparacoes com conjuntos diferentes e rejeita pacientes compartilhados entre validacao e teste.

## Fluxo de execucao

### 1. Preparar ambiente

Na raiz do repositório, com Python 3.10 a 3.12 recomendado:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Se a versao instalada for incompatível com os pacotes, crie outro ambiente com Python 3.12. Nao altere os dados originais.

### 2. Teste curto

```powershell
.\scripts\comparar_arquiteturas.bat
```

Usa quatro retinografias originais do conjunto de exploracao e a configuracao atual. Saida:

`results/gondar/architectures/exploration/RELATORIO.md`

### 3. Experimento completo e congelamento

```powershell
.\scripts\comparar_arquiteturas_completo.bat
.\scripts\congelar_arquiteturas.bat
.\scripts\verificar_arquiteturas.bat
```

O script de congelamento exige que o conjunto inteiro de exploracao tenha sido processado com a configuracao atual. A verificacao final em `check` somente roda quando os arquivos de configuracao permanecem identicos ao congelamento. Se os parametros mudarem, reexecute a exploracao. **Nao ajuste parametros a partir dos resultados de check.**

Se houver imagens repetidas ou pacientes compartilhados entre exploracao e check, essa separacao por arquivo **nao** prova independência clinica. Esta limitacao do Gondar permanece.

### 4. Benchmark no Raspberry Pi 4

Instale dependencias compativeis no seu Pi 4. Copie o mesmo repositorio e resultados, e execute `scripts/comparar_arquiteturas_completo.sh`. Compare o mesmo conjunto de imagens e configuracao. Registre p50, p95, RAM, temperatura e frequencia. Esses tempos nao incluem classificacao, camera nem o consumo total de tres modelos.

O modulo tem maior custo se a frequencia de acionamento dos filtros aumentar, portanto compare resultados por degradacao e custo por imagem, nao apenas medianas globais.

## Predicoes e rotulos clinicos

**Nao use os quatro nomes das pastas do Gondar como provas de ausencia das outras doencas.** Uma pessoa pode ter mais de uma doenca. O arquivo `labels_template.csv` produzido no experimento deixa os tres rotulos em branco de proposito.

Para rodar modelos TFLite ja treinados, crie um CSV de anotacoes com estas colunas:

```csv
image_id,patient_id,split,confirmed_dr,confirmed_glaucoma,confirmed_amd
<hash_da_imagem>,paciente_anonimo_001,validation,1,0,0
<outro_hash>,paciente_anonimo_002,test,0,1,0
```

Os valores confirmados devem ser 0 ou 1 quando conhecidos. Um campo vazio significa desconhecido. Um paciente nao pode participar simultaneamente de validacao e teste. Nao publique o CSV se houver dados identificaveis.

O JSON `config/model_registry_example.json` indica um arquivo TFLite distinto por politica e por doenca. Copie para `config/meus_modelos.json` e ajuste nomes dos modelos, `input_range`, formato da saída, classe positiva e se o resultado e logit ou probabilidade.

**O pré-processamento de treinamento e inferencia deve ser igual.** Nao avalie uma rede treinada em imagens comuns usando apenas imagens especializadas e declare que a diferenca resulta da politica. Para uma comparacao valida, treine modelos independentes, com a mesma arquitetura de rede e orcamento experimental, para cada politica, e avalie todos nas mesmas divisões por paciente. Evite tocar no teste final ate o congelamento.

Com modelos e rotulos validos:

```powershell
python scripts\gerar_predicoes_tflite.py --modelos config\meus_modelos.json --rotulos data\metadata\rotulos_confirmados.csv
```

A etapa executa TFLite sequencialmente. O modelo nao e treinado por esse comando. Exige `tflite-runtime` compativel ou `tensorflow` instalado separadamente, porque nao fazem parte de `requirements.txt` do projeto e podem ser pesados no Pi 4.

Se ja tiver scores gerados pelo treinamento:

```powershell
python scripts\avaliar_predicoes.py --csv data\metadata\predictions.csv
```

Colunas obrigatorias de `predictions.csv`:

`image_id,patient_id,policy,profile,split,truth,score`

`split` deve ser `validation` ou `test`. `truth` deve ser 0 ou 1 confirmado para o perfil correspondente. `score` deve ser probabilidade de doenca entre 0 e 1. Nao e permitido usar pacientes comuns a validacao e teste, nem amostras diferentes entre metodos.

Saidas diagnosticas em `results/diagnostic_comparison/`: `thresholds_validation.csv`, `diagnostic_metrics.csv`, `paired_diagnostic_delta_ci.csv` e `RELATORIO.md`.

## O que o pacote nao promete

- Nao gera imagens clinicamente validas nem recupera informacoes destruídas por reflexos ou desfoque severo.
- Nao treina modelos de IA automaticamente. Nao existem modelos ou rotulos confirmados no ZIP.
- Nao identifica qualidade clinica apenas com dados sinteticos.
- Nao prova eficacia do prototipo no SUS.
- Nao determina um unico vencedor por MAE, PSNR ou SSIM.
- Nao muda os notebooks originais nem `config/experiment.json`.

A escolha final precisa considerar resultados diagnósticos por doenca, estabilidade em outra base e custo do sistema completo no Raspberry Pi 4 de 2 GB. Se somente um perfil específico ajudar, o projeto pode manter apenas esse ramo. Esse resultado e valido cientificamente.
