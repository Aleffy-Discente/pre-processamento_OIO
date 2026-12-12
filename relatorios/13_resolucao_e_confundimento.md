# Problema da resolução: o que foi demonstrado e o que será testado

Data da atualização: 9 de dezembro de 2026. Código de referência: `main` em `2f93523d29ffc62f6d5010509dc51b5c5289c3c3`.

## Pergunta

Os métodos de pré-processamento realmente ajudam a distinguir as alterações da retina ou o modelo também aprende a reconhecer particularidades das fontes de imagens do Gondar?

## Evidência disponível

O manifesto original contém 3.848 arquivos e o manifesto de treinamento remove quatro cópias exatas, restando 3.844 imagens únicas por SHA-256. As classes vêm das pastas `normal`, `dr`, `glaucoma` e `amd`. Não são diagnósticos binários independentes.

| Resolução original | Quantidade | Observação |
| --- | ---: | --- |
| 512 × 512 | 2.478 | 1.074 normal, 1.098 RD e 306 glaucoma |
| 256 × 256 | 600 | Somente glaucoma |
| 300 × 300 | 511 | Somente DMRI |
| Outros tamanhos | 255 | Diversas classes |

Uma regra que olhou somente a resolução e foi aprendida no conjunto de treinamento acertou 63,60% das imagens no conjunto de teste. É uma prova concreta de que tamanho e classe estão relacionados, mas não prova que a MobileNet usa somente essa pista.

O estudo original de quatro classes avaliou 577 arquivos no teste com semente 42. Seus resultados foram: ALWAYS3 94,11% de acurácia e F1 macro de 94,54%; COMMON 93,24% e 93,66%; HYBRID 92,37% e 93,18%. O ALWAYS3 teve o maior resultado pontual, mas não foi validado com três inicializações nos arquivos revisados. Os intervalos de confiança da diferença no F1 macro entre ALWAYS3 e os demais incluem zero.

Nas 42 imagens de glaucoma de 512 × 512 do teste, ALWAYS3 acertou 21, COMMON acertou 16 e HYBRID acertou 17. Todas as 91 imagens de glaucoma de 256 × 256 foram acertadas pelos três métodos. O comportamento diferente entre os grupos é um sinal importante de potencial confundimento.

## Por que redimensionar não resolve

O treinamento original usa `input_size=224`; todas as entradas já têm 224 × 224 pixels na rede. Mas imagens redimensionadas preservam características diferentes de compressão, bordas, iluminação, textura e campo de visão. O mesmo tamanho final de tensor não torna as fontes equivalentes.

## Experimento controlado por tamanho original

Foi acrescentado `src/gondar_control512.py`, com comando `scripts/treinar_gondar_512.bat`. Ele utiliza somente imagens **originalmente** de 512 × 512 pixels, não imagens que foram ampliadas artificialmente para esse tamanho.

| Divisão preservada do estudo original | Normal | RD | Glaucoma | Total |
| --- | ---: | ---: | ---: | ---: |
| Treinamento | 752 | 767 | 214 | 1.733 |
| Validação | 160 | 169 | 50 | 379 |
| Teste | 162 | 162 | 42 | 366 |
| Total | 1.074 | 1.098 | 306 | 2.478 |

As mesmas quatro políticas GEOMETRY, COMMON, HYBRID e ALWAYS3 receberão a mesma lista de arquivos e os mesmos ajustes de treinamento. O modelo terá **três** classes de origem. O checkpoint principal será escolhido pelo maior F1 macro de validação, antes da análise do teste, com uma cópia auxiliar do checkpoint escolhido pela menor perda de validação. A política GEOMETRY informa se as alterações de cor agregam valor em relação à preparação geométrica.

A nova execução guarda tudo em `results/gondar/resolucao_512_v1/`. Ela não altera ou substitui os treinamentos e resultados anteriores.

## Métricas e interpretação

Registrar por semente e política: F1 macro das três classes, acurácia balanceada, acerto por categoria, matriz de confusão e diferenças pareadas com intervalo de confiança. Separar relatórios de validação e teste. Não comparar diretamente F1 macro do modelo de três classes com o F1 macro do modelo original de quatro classes, pois a tarefa mudou.

Este teste reduz a confusão causada **pela resolução original**, mas não corrige diferenças de câmera, hospital, população, rótulos, compressão, enquadramento e falta de identificação do paciente. Não há DMRI nesse subconjunto, então ele não responde à pergunta clínica completa.

O conjunto de teste original já foi examinado ao planejar este estudo. Logo, essa é uma análise exploratória, não uma confirmação independente.

## Critério de decisão

Não escolher o vencedor olhando apenas o maior número. Para considerar uma arquitetura promissora, exigir ganho consistente entre sementes, análise por classe, comparação com GEOMETRY e COMMON e ausência de sinais dominantes de confundimento. A escolha definitiva deverá ser feita em novas bases apropriadas para os três diagnósticos.
