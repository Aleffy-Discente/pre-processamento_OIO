# Resultados dos modelos de IA no Gondar

**Data do registro:** 9 de dezembro de 2026. **Tipo de estudo:** exploratório, classificação das quatro categorias de origem do Gondar. **Modelo:** MobileNetV3-Small compartilhada entre três vistas da imagem. **Sementes disponíveis:** somente **42**.

## O que exatamente foi treinado

Para cada uma das políticas COMMON, HYBRID e ALWAYS3, a mesma foto foi convertida em três vistas. Uma rede MobileNetV3-Small processou cada vista com pesos compartilhados. O programa fez a média das quatro saídas das três vistas para escolher uma categoria entre normal, RD, glaucoma e DMRI.

Isso **não equivale ao sistema final de três modelos independentes de triagem**. É um teste sobre os rótulos de origem da base, útil para investigar efeito do pré-processamento, mas sujeito a diferenças de origem das fotos.

## Resultado geral

O conjunto de teste contém **577 imagens**, divididas em 167 normais, 180 RD, 151 glaucoma e 79 DMRI.

| Método | Acertos de 577 | Acurácia | F1 macro | Acurácia balanceada | AUC macro |
| --- | ---: | ---: | ---: | ---: | ---: |
| ALWAYS3 | 543 | 94,11% | **94,54%** | 94,58% | 0,9924 |
| COMMON | 538 | 93,24% | 93,66% | 93,75% | 0,9916 |
| HYBRID | 533 | 92,37% | 93,18% | 93,08% | 0,9897 |

**Observação:** ALWAYS3 foi o melhor no teste disponível. **Não** podemos concluir que será melhor com outra inicialização, outro aparelho, outra população ou diagnósticos independentes.

## Acertos por classe no teste

| Classe de origem | Total | ALWAYS3 | COMMON | HYBRID |
| --- | ---: | ---: | ---: | ---: |
| Normal | 167 | 154 | 154 | 154 |
| RD | 180 | **180** | **180** | 174 |
| Glaucoma | 151 | **130** | 125 | 126 |
| DMRI | 79 | 79 | 79 | 79 |

O HYBRID errou seis imagens rotuladas como RD que os outros dois métodos acertaram. ALWAYS3 identificou cinco imagens a mais de glaucoma que COMMON e quatro a mais que HYBRID. Não há, nessas tabelas, prova de que os modelos tenham identificado alterações clínicas reais.

## Diferenças pareadas e incerteza

As mesmas fotos foram usadas por todas as políticas. O programa estimou intervalos de confiança por reamostragem dos grupos de nome-base, com **576 grupos** para 577 imagens, usando a semente 42.

| Comparação | Métrica | Diferença a favor de ALWAYS3 | Intervalo de 95% |
| --- | --- | ---: | --- |
| ALWAYS3 versus COMMON | Acurácia | +0,87 ponto percentual | -0,35 a +2,43 |
| ALWAYS3 versus COMMON | F1 macro | +0,88 ponto percentual | -0,30 a +2,35 |
| ALWAYS3 versus HYBRID | Acurácia | +1,73 ponto percentual | +0,17 a +3,30 |
| ALWAYS3 versus HYBRID | F1 macro | +1,37 ponto percentual | -0,12 a +2,82 |

O intervalo de F1 macro inclui zero nas duas comparações. A diferença de acurácia entre ALWAYS3 e HYBRID ficou positiva nessa reamostragem, mas os grupos **não são pacientes**, só há **uma inicialização**, e o conjunto de teste já foi analisado para orientar mudanças. Não transformar esse resultado em comprovação clínica.

## A associação entre tamanho original e classe

A divisão de teste tem **91 imagens de 256 × 256**, todas glaucoma, e **78 de 300 × 300**, todas DMRI. Os três métodos acertaram todas essas 169 fotos.

Na resolução original **512 × 512**, há **366 imagens de teste** de três classes: normal, RD e glaucoma. Os acertos foram:

| Método | Acertos entre 366 imagens | Acurácia nesse subconjunto |
| --- | ---: | ---: |
| ALWAYS3 | 332 | 90,71% |
| COMMON | 327 | 89,34% |
| HYBRID | 328 | 89,62% |

O contraste mais revelador aparece para glaucoma:

| Método | Glaucoma em 512 × 512 | Glaucoma em 256 × 256 |
| --- | ---: | ---: |
| ALWAYS3 | 21 de 42 = **50,0%** | 91 de 91 = 100% |
| COMMON | 16 de 42 = **38,1%** | 91 de 91 = 100% |
| HYBRID | 17 de 42 = **40,5%** | 91 de 91 = 100% |

Esse padrão não prova um mecanismo específico do modelo. Mas revela que a medida geral de acurácia esconde uma fragilidade importante por origem técnica da imagem. Um classificador baseado somente na resolução original já obteve **63,60% de acurácia** no teste.

## Validação versus teste

Na validação, COMMON teve F1 macro **93,63%**, ALWAYS3 **93,18%** e HYBRID **92,67%**. A ordem mudou no teste, em que ALWAYS3 ficou na frente. Isso reforça a cautela diante de diferenças pequenas.

O código escolhe o checkpoint pela **menor perda de validação**, e não pelo maior F1 macro. Nos históricos publicados, os checkpoints selecionados correspondem às épocas **5 para COMMON**, **3 para HYBRID** e **5 para ALWAYS3**. A época 6 teve F1 de validação maior que a época escolhida para os três métodos, mas isso não prova que seria melhor no teste. Uma revisão futura pode guardar ambos os critérios em separado, escolhendo previamente o principal.

## Hardware e execução

Os metadados `model_metadata.json` da semente 42 registram `training_device = cpu`. A presença de uma RTX 4050 de 6 GB no notebook **não implica** que essa GPU tenha sido usada nesse treinamento. O código pode detectar CUDA; confirmar a instalação do PyTorch e registrar a GPU antes de repetir é útil. O treinamento foi executado no computador, não no Raspberry Pi.

## O que NÃO foi comprovado

- Que ALWAYS3 seja clinicamente melhor para qualquer doença.
- Que glaucoma possa ser triado com 86% de sensibilidade fora desse conjunto.
- Que DMRI tenha 100% de reconhecimento em imagens de outras câmeras.
- Que o pré-processamento específico seja superior em três modelos binários independentes.
- Que o método atende metas de tempo e memória no Raspberry Pi 4.
- Que os resultados das sementes 43 e 44 existam: não foram encontrados nas fontes verificadas.

## Leitura recomendada do resultado

**ALWAYS3 é a referência exploratória de desempenho atual.** COMMON continua a referência de menor complexidade. HYBRID continua uma hipótese de engenharia promissora, mas as regras adaptativas atuais precisam ser revistas e justificadas. A questão de maior prioridade não é aumentar filtros, e sim obter uma comparação menos contaminada pelas diferenças da base.
