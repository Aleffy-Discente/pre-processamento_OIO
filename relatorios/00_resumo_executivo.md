# Resumo executivo do estado do projeto

**Data de referência:** 9 de dezembro de 2026. **Natureza:** pesquisa experimental, não sistema de diagnóstico validado.

## Questão central

> O pré-processamento específico para retinopatia diabética, glaucoma e DMRI melhora o desempenho dos modelos o suficiente para compensar seu custo em um Raspberry Pi 4 com 2 GB de RAM, quando comparado com uma preparação compartilhada?

O objetivo não é provar que o método simples ou o método de três perfis está certo. É descobrir qual entrega melhor reconhecimento de alterações relevantes, com tempo e memória aceitáveis no equipamento real.

## O que existe

- Código de preparação geométrica, controle de qualidade, ajustes comuns e tratamentos específicos para três destinos.
- Comparação entre GEOMETRY, COMMON, HYBRID, ALWAYS3, ALWAYS3_REDUNDANT e LEGACY_FIXED em imagens e benchmark de PC.
- Estudo de classificação exploratória com **uma MobileNetV3-Small compartilhada entre três versões de cada imagem**. O modelo tenta identificar a **classe de origem da pasta**, entre normal, RD, glaucoma e DMRI. **Não são três diagnósticos independentes.**
- Metadados de 3.848 arquivos catalogados e 3.844 imagens únicas, após remoção de duplicatas exatas.

## Resultado mais recente

| Política | Imagens certas de 577 | Acurácia | F1 macro |
| --- | ---: | ---: | ---: |
| ALWAYS3 | 543 | 94,11% | 94,54% |
| COMMON | 538 | 93,24% | 93,66% |
| HYBRID | 533 | 92,37% | 93,18% |

**Observação:** somente a semente 42 está disponível nos resultados publicados e no ZIP recebido. O ALWAYS3 foi o melhor **nesse teste exploratório**. O intervalo de confiança da diferença de F1 macro entre ALWAYS3 e HYBRID inclui zero. Não há comprovação de vantagem estável ou clínica.

## Alerta principal

A classificação pode ser facilitada por características da base. Há 600 arquivos com 256 × 256 pixels, todos rotulados como glaucoma, e 511 arquivos com 300 × 300, todos rotulados como DMRI. No teste, os três métodos acertaram as 91 imagens de 256 × 256 e as 78 imagens de 300 × 300. Mas, para glaucoma entre as imagens de 512 × 512, os acertos foram **21/42 no ALWAYS3**, **16/42 no COMMON** e **17/42 no HYBRID**. O resultado de glaucoma varia fortemente conforme a origem técnica da imagem.

Não é possível afirmar que o modelo aprendeu exclusivamente sinais de doença. Tampouco seria correto declarar que ele usa *somente* a resolução, porque a rede recebe a imagem já transformada e pode aprender outras diferenças visuais correlacionadas com a fonte.

## Custos medidos

No benchmark de **seis imagens com três repetições, em um PC Windows**, as medianas do pré-processamento foram COMMON **52,74 ms**, HYBRID **66,06 ms**, ALWAYS3 **89,18 ms**. Isso não inclui a inferência dos modelos e não representa o Raspberry Pi 4.

## Decisão recomendada

1. **Não descartar o híbrido nem declarar ALWAYS3 vencedor definitivo.** Conservar COMMON e ALWAYS3 como referências.
2. **Finalizar as sementes 43 e 44**, caso ainda estejam ausentes, sem mudar o conjunto de teste.
3. **Auditar o viés de resolução e possíveis duplicatas relacionadas**, estabelecendo uma avaliação que controle a origem das imagens.
4. **Avaliar dados com rótulos adequados por doença**, preferencialmente com identificador de paciente e validação externa.
5. **Medir o sistema completo no Raspberry Pi 4**, incluindo processamento, três inferências, tempo e memória.

## Como usar este resumo na reunião

Dizer que já existe uma prova de conceito funcional e uma comparação exploratória, que o método com três tratamentos fixos pontuou melhor **neste conjunto**, mas que a base tem um problema de composição que impede escolher a arquitetura final. A proposta imediata é melhorar a validade da comparação, e não adicionar filtros por tentativa.
