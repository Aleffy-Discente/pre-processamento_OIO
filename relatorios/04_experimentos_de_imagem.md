# Experimentos de qualidade visual e custo de processamento

**Escopo:** observações sobre imagens e execução. Esses experimentos **não medem diagnóstico**.

## Linha de evolução dos experimentos

1. **Estudo inicial E00 a E05.** Testou diferentes combinações de preparo geométrico, correções comuns e filtros específicos. Incluiu comparação entre executar uma etapa comum uma vez e repeti-la para cada perfil.
2. **Estudo pareado com degradações artificiais.** Em 100 fotos originais, avaliou correções após escurecer, reduzir contraste, criar sombras, adicionar ruído, desfocar e adicionar reflexos, em três intensidades.
3. **Estudo de arquiteturas.** Comparou GEOMETRY, COMMON, HYBRID, ALWAYS3, ALWAYS3_REDUNDANT e LEGACY_FIXED usando a mesma etapa compartilhada quando aplicável. Registrou custo, recuperação fotométrica e decisões de filtros.
4. **Estudo exploratório com IA.** Avaliou COMMON, HYBRID e ALWAYS3 em classificação de quatro classes de origem. Seus resultados estão no relatório separado `05_resultados_dos_modelos.md`.

## O que as medidas visuais respondem

| Medida | O que indica | O que não indica |
| --- | --- | --- |
| Erro médio absoluto, MAE | Diferença média entre os valores dos pixels de duas imagens alinhadas | Se uma microlesão ficou mais reconhecível para o classificador |
| SSIM | Semelhança estrutural geral entre imagens | Preservação de cada lesão pequena e qualidade diagnóstica |
| Recuperação após degradação | Quanto a saída se aproximou da imagem antes da degradação artificial | Como o filtro se comporta em toda captura real |
| Cobertura do campo | Quanto do campo original permanece aproveitável na comparação | Se todas as estruturas anatômicas necessárias foram conservadas |
| Tempo de processamento | Custo do código de pré-processamento no computador testado | Tempo final com inferência no Raspberry Pi |

Uma política que modifica pouco os pixels tende a evitar penalidades de algumas métricas. Isso **não é prova de que seja melhor** para reconhecer doença. Pelo mesmo motivo, produzir uma imagem mais clara ou mais contrastada não prova benefício clínico.

## O que o sistema de qualidade sinalizou

No experimento pareado de 100 imagens originais, os indicadores marcaram:

| Indicador em imagens originais | Percentual sinalizado |
| --- | ---: |
| Possível desfoque | 40% |
| Iluminação irregular | 89% |
| Candidata a ajuste de cor | 98% |
| Contraste baixo | 11% |
| Reflexos candidatos | 1% |

São **flags automáticas**, não diagnósticos visuais de profissionais. Sem avaliação independente de qualidade das 100 fotos, não podemos calcular quantos alertas são falsos. Os dados sugerem investigar a calibração dos limiares, especialmente iluminação, cor e desfoque.

Nas versões artificiais, as taxas de detecção registradas foram **99% para desfoque**, **70% para escurecimento**, **83,3% para contraste reduzido**, **84,7% para sombra** e **100% para reflexo**. São sensibilidades sobre alterações artificiais conhecidas, não validação clínica de qualidade de captura.

## O que aconteceu ao aplicar filtros sempre

No perfil de RD, para as degradações artificiais em três intensidades, o ganho médio de recuperação em relação à imagem original foi:

| Problema artificial | HYBRID | ALWAYS3 | Maior recuperação de pixel |
| --- | ---: | ---: | --- |
| Escurecimento | +3,88 | +9,64 | ALWAYS3 |
| Sombra | +0,65 | +5,35 | ALWAYS3 |
| Contraste reduzido | -1,23 | -1,76 | HYBRID |
| Desfoque | -0,01 | -5,75 | HYBRID |
| Reflexo | -0,10 | -8,33 | HYBRID |
| Ruído | -2,97 | -9,11 | HYBRID |

**Interpretação:** filtros fixos ajudaram a aproximar pixels de uma referência em alguns problemas e pioraram outros. O HYBRID evitou parte dos danos, mas também pode ter deixado de corrigir casos úteis. Não há vencedora universal e esse resultado não corresponde a desempenho de modelo de IA.

## Benchmark de arquitetura no PC

Foram **seis imagens e três repetições por política**, totalizando 18 medições. O ambiente registrado foi Windows 11, processador Intel, Python 3.14.7 e OpenCV 5.1.0, com duas threads do OpenCV. Não houve inferência de modelos.

| Arquitetura | Tempo mediano | P95, 95% das medições abaixo deste valor | Pico de RAM do processo |
| --- | ---: | ---: | ---: |
| GEOMETRY | 33,53 ms | 39,08 ms | 120,98 MiB |
| COMMON | 52,74 ms | 88,51 ms | 120,98 MiB |
| HYBRID | 66,06 ms | 109,02 ms | 120,99 MiB |
| ALWAYS3 | 89,18 ms | 125,38 ms | 124,35 MiB |
| ALWAYS3_REDUNDANT | 195,51 ms | 292,61 ms | 122,73 MiB |
| LEGACY_FIXED | 119,94 ms | 134,43 ms | 122,10 MiB |

O ALWAYS3 foi cerca de **35% mais lento que o HYBRID**, tomando o HYBRID como referência, e o HYBRID foi aproximadamente **25,9% mais rápido que ALWAYS3**, tomando ALWAYS3 como referência. As duas frases usam denominadores distintos e não devem ser confundidas. Compartilhar a etapa comum reduziu o tempo em relação ao ALWAYS3_REDUNDANT.

**Limite:** seis imagens são poucas para estimar o tempo de operação em outras câmeras ou no Raspberry Pi. O pico de memória também é do processo Python no PC e não da aplicação embarcada.

## Benchmark antigo E00 a E05

Em outro ensaio com 40 imagens e três repetições, as medianas medidas foram **E05 95,45 ms**, **E04 119,65 ms** e **E04 redundante 313,58 ms**. Não compare diretamente essas medianas com o benchmark das arquiteturas como se fossem a mesma medição. Os conjuntos e condições de medição diferem.

## O que isso ensina

É justificável compartilhar operações realmente iguais. Já a decisão de **aplicar ou não as correções específicas** continua uma hipótese. Os filtros devem ser analisados por condição de imagem e, sobretudo, pelo efeito sobre a tarefa de classificação da doença.
