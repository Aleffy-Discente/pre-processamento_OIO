# Resultados com três sementes (42, 43 e 44) na GPU

**Data do registro:** 15 de dezembro de 2026. **Tipo de estudo:** exploratório, classificação das quatro pastas de origem do Gondar (normal, RD, glaucoma, DMRI). **Não é diagnóstico clínico.**

## Como foi feito

| Item | Valor |
| --- | --- |
| Commit do código | `71bed4e` (merge do PR 2). Pipeline de pré-processamento idêntico ao da semente 42 original: impressão digital `cb6b6198373b6c2a`. |
| Split | O mesmo de antes, `split_sha256 cddd...80dc`. Teste com 577 imagens (167 normais, 180 RD, 151 glaucoma, 79 DMRI). |
| Modelo | MobileNetV3-Small com pesos ImageNet, compartilhada entre três vistas, 4 saídas, no máximo 8 épocas, paciência 3. |
| Hardware | NVIDIA GeForce RTX 4050 Laptop (6 GB), PyTorch 2.11 + CUDA 12.8, Windows 11. |
| Duração | 32 minutos para os 9 modelos (3 sementes × 3 políticas). Pico de VRAM: 231 MiB. Na CPU, cada modelo levava de 20 a 25 minutos. |
| Sementes | 42, 43 e 44. **A semente 42 foi retreinada na GPU** com `--sobrescrever`, para que as três rodassem no mesmo dispositivo. |
| Arquivos | `results/gondar/multiclass_v1/` (`RELATORIO_SEMENTES.md`, `estabilidade_entre_sementes.csv`, `paired_delta_bootstrap.csv`, `criterio_checkpoint.csv`) e `results/gondar/auditoria_v2/impacto_vazamento.csv`. |

## Resultado geral no teste

| Semente | Política | Acertos de 577 | Acurácia | F1 macro | AUC macro |
| --- | --- | ---: | ---: | ---: | ---: |
| 42 | ALWAYS3 | 534 | 92,55% | 93,25% | 0,990 |
| 42 | COMMON | 533 | 92,37% | 93,09% | 0,990 |
| 42 | HYBRID | 531 | 92,03% | 92,84% | 0,990 |
| 43 | ALWAYS3 | 532 | 92,20% | 92,84% | 0,991 |
| 43 | COMMON | 535 | 92,72% | 93,19% | 0,990 |
| 43 | HYBRID | 541 | 93,76% | 94,18% | 0,992 |
| 44 | ALWAYS3 | 526 | 91,16% | 91,82% | 0,990 |
| 44 | COMMON | 529 | 91,68% | 92,29% | 0,988 |
| 44 | HYBRID | 534 | 92,55% | 93,02% | 0,989 |

**Média das três sementes (F1 macro, com desvio-padrão):**

| Política | F1 macro | Faixa | Recall glaucoma | Recall normal |
| --- | ---: | --- | ---: | ---: |
| HYBRID | **93,34% ± 0,73** | 92,84 a 94,18 | 84,6% | 90,6% |
| COMMON | 92,86% ± 0,49 | 92,29 a 93,19 | 84,3% | 89,2% |
| ALWAYS3 | 92,64% ± 0,74 | 91,82 a 93,25 | 86,1% | 85,4% |

## O que os números dizem

**Observação 1. Nenhuma política vence de forma estável.** Em cada par de políticas, a diferença de F1 macro muda de sinal entre as sementes, e nenhum intervalo de confiança de 95% exclui o zero. As diferenças médias são de 0,2 a 0,7 ponto percentual, menores que a variação entre sementes de uma mesma política (até 1,4 ponto).

**Observação 2. A vantagem do ALWAYS3 publicada em 9/12 não se repetiu.** Na CPU, a semente 42 deu ALWAYS3 com 94,54%. Na GPU, a mesma semente deu 93,25%, e na média das três sementes o ALWAYS3 ficou em último. Trocar só o dispositivo moveu o resultado em cerca de 1,3 ponto, o mesmo tamanho das diferenças entre políticas. A conclusão de D04 (ALWAYS3 como melhor candidato exploratório) deve ser revista.

**Observação 3. O problema está quase todo em normal × glaucoma.** Somando os 9 modelos, 81% dos erros no teste são glaucoma classificado como normal (200 casos) ou normal classificado como glaucoma (160). RD e DMRI ficam entre 97% e 100% de recall em todas as execuções. As políticas trocam um erro pelo outro: o ALWAYS3 tem o maior recall de glaucoma (86%) e o menor de normal (85%).

**Observação 4. No recorte 512 × 512, o glaucoma é instável.** Nas imagens de mesma resolução (normal, RD e glaucoma, 366 no teste), o recall de glaucoma vai de **31% a 74%** conforme a semente e a política (42 imagens de glaucoma). Exemplo: HYBRID teve 33% na semente 42, 74% na 43 e 31% na 44. Nas resoluções exclusivas de uma classe (256 × 256 e 300 × 300), os acertos continuam perto de 100%. O modelo ainda depende muito da origem técnica da imagem para reconhecer glaucoma.

**Observação 5. O vazamento por quase-duplicatas pesa pouco.** Sem as 17 imagens de teste que têm cópia no treino, o F1 cai de 0,1 a 0,5 ponto em todas as execuções e a ordem não muda.

**Observação 6. O critério de checkpoint não muda o quadro.** Em 5 dos 9 modelos, a época de menor perda de validação também é a de maior F1. Nos outros 4, a diferença de F1 na validação é de até 1,2 ponto. O critério pré-definido (menor perda) foi mantido.

## Interpretação

Com o Gondar e esta rede, **o pré-processamento específico não produz ganho mensurável** na tarefa de quatro pastas. As três políticas empatam dentro do ruído entre sementes. Pela matriz de decisão do `07_plano_de_melhoria.md` (item 4: com desempenho comparável, preferir o mais simples), o **COMMON** passa a ser a referência mais defensável no momento. Ele tem o menor custo (52,7 ms contra 89,2 ms do ALWAYS3 no PC) e o menor desvio entre sementes.

Isso **não prova** que os filtros específicos são inúteis. A tarefa atual tem pouca margem (RD e DMRI já estão em quase 100%, em parte por pistas de origem) e o único ponto difícil, o glaucoma em 512 × 512, tem só 42 imagens no teste. Com esse tamanho, a diferença precisaria ser muito grande para aparecer.

## Possíveis melhorias, em ordem de prioridade

1. **Mais sementes, não mais filtros.** Com desvio de cerca de 0,7 ponto, três sementes não separam diferenças de 0,5 ponto. Na GPU, cada semente leva cerca de 11 minutos para as três políticas, então 10 sementes (42 a 51) ficam em menos de 2 horas. Comando: `scripts\treinar_sementes.bat --seeds 42 43 44 45 46 47 48 49 50 51 --exigir-gpu`.
2. **Estudo focado em normal × glaucoma no recorte 512 × 512.** É onde está a dificuldade real e onde a resolução não entrega a resposta. O script `scripts\treinar_gondar_512.bat` já existe para isso. Relatar sensibilidade de glaucoma com intervalo de confiança.
3. **Estudo v2 com as correções já identificadas:** desfoque calculado sem ser afetado pela ampliação (hoje marca 100% das imagens de DMRI) e split que mantém os grupos de quase-duplicatas na mesma partição (`grupos_quase_duplicatas.csv`). Exige retreinar tudo e um teste novo.
4. **Isolar os filtros com treino**, agora que roda rápido na GPU: `scripts\isolar_filtros.bat --treinar --seeds 42 43 44`. Responde se o CLAHE de glaucoma, sozinho, muda o recall de glaucoma.
5. **Base externa com rótulos de glaucoma** (por exemplo, com diagnóstico confirmado e ID de paciente) para confirmar qualquer efeito. O teste do Gondar já foi consultado várias vezes e não serve mais como confirmação.
6. **Medição no Raspberry Pi 4** com o modelo exportado: `python scripts\exportar_modelo_onnx.py --seed 43 --policy COMMON` e depois `scripts/benchmark_raspberry.sh` no Pi. Se as políticas empatam em desempenho, o custo no Pi decide.
7. **Fixar o dispositivo de treino.** Registrar sempre CPU ou GPU e não misturar os dois numa comparação. `--exigir-gpu` já evita a queda silenciosa para a CPU.

## Frases seguras para apresentar

- "Com três sementes, COMMON, HYBRID e ALWAYS3 empatam no Gondar. As diferenças (menos de 1 ponto de F1) são menores que a variação entre sementes."
- "O resultado anterior favorável ao ALWAYS3 vinha de uma única execução e não se repetiu."
- "O principal erro dos modelos é confundir glaucoma com normal, e nas imagens de mesma resolução esse acerto varia de 31% a 74%."

Evite: "HYBRID é o melhor método." A média dele é a mais alta, mas a diferença não é estável.
