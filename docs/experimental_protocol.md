# Protocolo experimental inicial

## Escopo
A prova de conceito avalia o processamento de imagens RGB de retinografia, sem treinamento, inferência, diagnóstico ou pós-processamento. O OIO+ usa Raspberry Pi 4 Model B (2 GB) (a proposta inicial citava Pi 5) e câmera portátil. O método é uma hipótese de engenharia: uma etapa comum, três perfis opcionais e seleção de correções pela imagem.

## Gondar: resultados do notebook 01 fornecido
- 3.848 arquivos válidos; 8 envolvidos em quatro pares de duplicatas exatas; 200 amostras.
- RD 1.204; glaucoma 1.007; DMRI 525; normal 1.112.
- 2.478 imagens de 512 x 512; 600 de 256 x 256; 511 de 300 x 300; 259 com outras dimensões.
- As contagens locais por classe não coincidem com as contagens do artigo discutidas anteriormente. Use o CSV local como referência e investigue a proveniência; não altere rótulos para coincidir.
- O CSV contém dimensões e SHA-256, mas não IDs de paciente nem anotações anatômicas. Arquivos com nomes semelhantes e extensões diferentes podem representar versões da mesma captura. SHA-256 não identifica duplicatas visuais.
- A grade apresentada no notebook mostra imagens com tonalidades e aparência muito diferentes; não sabemos se resultam de aquisição, compressão ou processamento anterior. Trate os arquivos como fontes disponíveis, não como capturas comprovadamente brutas.
- Resolução e classe estão associadas. As medidas de qualidade podem refletir essa associação. Não estime eficácia diagnóstica por classe com estes dados.

## Etapas
1. Notebook 02: explorar métricas e exemplos; verificar comportamento sob perturbações sintéticas; revisar limites.
2. Notebook 03: comparar geometria e correções comuns.
3. Notebooks 04–06: comparar cada perfil com o mesmo tratamento comum; aplicar a todas as classes.
4. Congelar `config/experiment.json` antes do notebook 07; o arquivo é registrado nos resultados.
5. Notebook 07: executar os seis métodos sobre as mesmas imagens de verificação. Por padrão, até oito por classe.
6. Notebook 08: medir latência total e RSS do processo em CPU, com aquecimento, ordem aleatória e três repetições; por padrão até 40 imagens. Repetir no Raspberry Pi 4 Model B (2 GB) com `scripts/benchmark_raspberry.py`.

## Critérios de análise
- Revisar exemplos antes/depois, área retiniana, saturação, cor, contraste e preservação estrutural.
- SSIM é calculado na parte interna da máscara com geometria alinhada; não mede preservação de lesões. Para E00 e E01 as referências podem ser diferentes.
- `review` indica suspeita heurística, não imagem clinicamente não classificável. As políticas adaptativas não aplicam correções quando há esse sinal; as saídas experimentais ainda são geradas para comparação.
- Sem rótulos de qualidade ou máscaras, não medir sensibilidade de detecção de artefatos ou IoU de FOV. As degradações sintéticas avaliam somente respostas controladas; não substituem imagens reais.
- Não usar os rótulos como entrada das transformações. O perfil é o destino da imagem. Cada imagem percorre os três perfis, inclusive imagens da classe normal.
- A divisão exploração/verificação é por imagem, não por paciente, e não garante independência de versões da mesma captura.
- Medir p50, p95, RSS absoluto e incremento amostrado. O RSS do kernel inclui outras alocações. A meta inicial de 500 ms e desejável de 200 ms para o conjunto são propostas, não requisitos do edital.
- Para uma etapa posterior, usar imagens portáteis, anotações de qualidade e de anatomia; comparar generalização e preservar as divisões oficiais. Novas capturas humanas dependem do protocolo e das autorizações pertinentes.

## O que ficou de fora
Localização do disco óptico e da mácula, recortes anatômicos, Retinex, inpainting, filtros de redução de ruído, modelos auxiliares e qualquer classificação. São opções futuras; não se assumem necessárias ou superiores.
