# Protocolo de comparacao diagnostica: HYBRID versus ALWAYS3

## Pergunta

A aplicacao condicional dos tres filtros especificos, apos uma etapa comum, melhora a deteccao de RD, glaucoma e DMRI o suficiente para justificar seu custo adicional no Raspberry Pi 4 de 2 GB quando comparada a gerar sempre tres imagens especificas?

## O que muda em relacao aos CSVs sinteticos

SSIM, MAE, PSNR e ganho de restauracao nao medem lesoes ou diagnostico. O novo pacote treina **modelos supervisionados separados** em entradas preparadas pelo proprio codigo de cada politica e avalia previsoes na mesma divisao de pacientes. A comparacao diagnostica utiliza o `src/diagnostic_compare.py` da atualizacao anterior.

Politicas: `COMMON` usa apenas etapa comum; `HYBRID` utiliza filtros condicionais; `ALWAYS3` aplica filtros especificos fixos sobre a **mesma etapa comum**. Opcionalmente e possivel acrescentar `GEOMETRY` e `LEGACY_FIXED` em `config/diagnostic_study.json`. `ALWAYS3_REDUNDANT` nao precisa de outro modelo, pois as saidas sao identicas ao ALWAYS3 compartilhado, quando os resultados sao calculados corretamente. Testar redundancia apenas no benchmark.

## Dados necessarios

Crie `data/metadata/diagnostic_manifest.csv` com:

```csv
image_id,path,patient_id,split,confirmed_dr,confirmed_glaucoma,confirmed_amd,annotation_source,sha256
imagem_001,data/raw/minha_base/imagem001.jpg,pessoa_anonima_001,train,1,0,0,protocolo_de_rotulagem,hash_real
imagem_002,data/raw/minha_base/imagem002.jpg,pessoa_anonima_002,validation,0,1,0,protocolo_de_rotulagem,hash_real
imagem_003,data/raw/minha_base/imagem003.jpg,pessoa_anonima_003,test,0,0,1,protocolo_de_rotulagem,hash_real
```

Essas linhas sao apenas **exemplo de formato**, nao diagnosticos reais. `image_id` deve ser unico, `path` e relativo a raiz e existir, `patient_id` identifica anonimante o paciente. `split` deve ser `train`, `validation` ou `test`. Marque `0` so quando a ausencia da DOENCA foi confirmada. Deixe em branco quando desconhecida. Linhas sem nenhum dos tres rotulos serao ignoradas e nao precisam de `patient_id` ou `split`; qualquer linha com ao menos um rotulo conhecido precisa ter os dois campos. Nao converta automaticamente o rotulo da pasta Gondar para tres valores binarios.

- Nao misturar olhos/capturas do mesmo paciente em splits distintos.
- Auditar duplicatas visuais e bases publicas reutilizadas. SHA-256 sozinho nao detecta imagens recortadas ou recomprimidas.
- Manter `test` isolado do ajuste de hiperparametros, limiares e selecao de filtros.
- Preferir bases com rótulos independentes para as tres doencas. Com pacientes/rotulos incompletos, sera possivel avaliar apenas as tarefas validas.
- Nao compartilhar dados identificaveis de pacientes; verifique licencas e requisitos eticos antes de disponibilizar retinografias.

## Treinamento controlado

O `src/diagnostic_training.py` usa MobileNetV3-Small, uma saida logit binaria por doenca, BCE com peso para a classe positiva e o mesmo conjunto de parametros, sementes e pacientes para todas as politicas. A imagem RGB de cada metodo e redimensionada para `input_size`, normalizada com estatisticas ImageNet e processada pelo mesmo codigo em treino, validacao e teste. O arquivo `config/diagnostic_study.json` define epocas, taxa de aprendizagem, batch, pesos e sementes. Os pesos `imagenet` normalmente sao baixados pelo `torchvision` na primeira execucao. Treinar com `--pesos none` testa o codigo, mas nao e a configuracao recomendada para comparacao cientifica.

Os modelos guardados sao `.pt` e as previsoes CSV sao produzidas diretamente com PyTorch. **Nao sao arquivos TFLite prontos para executar no Raspberry Pi**. O conjunto dos experimentos de classificacao deve ser treinado no PC, preferencialmente com GPU. Depois de selecionar candidatos, faca conversao/implantacao e benchmark real no Pi 4, verificando equivalencia numerica entre modelos antes/depois da conversao.

Para uma analise robusta, use varias sementes, documente o periodo de treino, compare curvas de loss e faca validacao externa em outra base ou outro dispositivo. Mesmo com validacao externa, o prototipo nao esta autorizado para uso clinico.

## Metricas e regras de interpretacao

O modulo antigo `diagnostic_compare` escolhe o limiar de classificacao **so na validacao**, priorizando sensibilidade sob especificidade minima e desempate por F2. No teste, calcula TP, FN, TN, FP, sensibilidade, especificidade, precisao, F1, F2, ROC AUC, average precision e IC95 por bootstrap de pacientes. As diferencas pareadas entre politicas utilizam os **mesmos pacientes**.

Compare, nesta ordem:

1. **Sensibilidade por doenca e falsos negativos**, sem queda clinicamente inaceitavel de especificidade.
2. F1 e AUC, intervalos de confianca e estabilidade entre sementes.
3. Custos computacionais reais de camera + pre-processamento + tres inferencias sequenciais no Raspberry Pi 4 de 2 GB. Os tempos de treinamento no PC nao sao benchmark embarcado.
4. Comportamento em uma base externa de equipamento portatil e em imagens inadequadas para leitura. Meça tambem taxa de recaptura.

A proposta COMPET aponta metas de sensibilidade >= 0,90 e F1 >= 0,85 por condicao, alem de latencia e memoria. **Metas nao substituem validacao clinica**. Os minimos de dez positivos/negativos por divisao sao apenas criterios computacionais de execucao do exemplo e nao asseguram poder estatistico para declarar equivalencia ou nao inferioridade. Nao atribua `vencedor` automatico se os IC se sobrepoem ou o teste e pequeno.

## Limites atuais

O Gondar do projeto tem origem, processamento previo e identificadores de paciente desconhecidos. As pastas sao categorias de origem, nao comprovacao de ausencia de comorbidades. O arquivo `architectures.zip` que voce enviou tem somente metricas e template de rotulos vazio. Por isso ele sozinho nao permite treinar e comparar os classificadores de modo valido.

## Arquivos para revisao completa com o assistente

- Repositorio no commit efetivo ou ZIP **somente de codigo**: `src/`, `scripts/`, `config/`, `requirements*.txt`, `tests/`.
- `data/metadata/manifest.csv`, `samples.csv`, e `diagnostic_manifest.csv` **anonimizado** com a origem das anotacoes e split por paciente.
- Detalhamento das bases, licencas, definicao de casos positivos/negativos, repeticoes, metadados do equipamento e resolucao original.
- Sem precisar anexar as imagens, envie inicialmente `results/diagnostic_study/` com `model_metadata.json`, `training_history.csv`, `all_predictions.csv`, `diagnostic_metrics.csv`, `paired_diagnostic_delta_ci.csv` e `RELATORIO.md` por semente.
- Para auditar ou executar inferencia individual, seriam necessarios os pesos `.pt` ou `.tflite` de **cada** politica/doenca e um conjunto **autorizado e desidentificado** de retinografias que permita reproduzir previsoes.
- Para julgar custo na placa: `results/gondar/architectures/.../benchmark_raw.csv`, `benchmark_summary.csv`, registro de CPU/RAM/temperatura, versao do Raspberry Pi OS, quantidade de threads, frequencia e tempo por modelo, com webcam/camera real.

Nao envie identificadores diretos de pacientes nem dados sem permissao. Uma revisao estatistica preliminar pode ser feita apenas com previsoes anonimizadas, manifests e logs.
