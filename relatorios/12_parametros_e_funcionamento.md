# Parâmetros atuais e detalhes de implementação

**Referência:** `src/quality.py`, `src/preprocessing.py`, `src/adaptive.py`, `src/architecture_compare.py` e `config/experiment.json` da árvore `2f93523d29ffc62f6d5010509dc51b5c5289c3c3`.

Este arquivo registra **o que o código fazia em 9 de dezembro de 2026**. Os números abaixo não foram aprovados como parâmetros clínicos. Não altere valores apenas porque parecem altos ou baixos: cada revisão exige um experimento comparável.

## 1. Caminho da imagem no código

1. `prepare` recebe uma retinografia RGB. A função calcula uma máscara aproximada do campo retiniano e decide se o recorte é confiável.
2. `fov_mask` usa o maior valor entre vermelho, verde e azul, um limiar, fechamento morfológico e o maior componente conectado. O resultado define área visível e limites de recorte. Se a máscara for pouco confiável, preserva o enquadramento em vez de recortar com uma região suspeita.
3. `letterbox` redimensiona a área para um quadrado de 512 × 512 pixels, mantendo a proporção e preenchendo as bordas com preto quando necessário. A máscara acompanha a transformação.
4. `quality` calcula indicadores no interior da máscara, reduzindo interferência das bordas. `flags` compara cada indicador com um limiar. `review_reasons` identifica situações que exigem cautela.
5. `common` decide quais correções compartilhadas executar segundo a política. `specific` produz, quando aplicável, as versões destinadas a RD, glaucoma e DMRI.
6. No estudo de IA, `render_views` transforma as três versões em entradas de 224 × 224 pixels, normalizadas para a MobileNetV3-Small com média e desvio padrão associados aos pesos ImageNet. O modelo calcula as quatro saídas para cada vista e depois a média dessas saídas.

A preparação geométrica para 512 × 512 e o redimensionamento posterior para 224 × 224 são etapas distintas. **Não confundir 512 com o tamanho final entregue à IA no estudo exploratório.**

## 2. Parâmetros do campo retiniano

| Chave do JSON | Valor | Efeito no código |
| --- | ---: | --- |
| `work_size` | 512 | Tamanho quadrado da imagem preparada. |
| `opencv_threads` | 2 | Threads configuradas para OpenCV. |
| `fov.threshold` | 12 | Limiar aproximado para diferenciar pixels visíveis de fundo escuro. |
| `fov.min_fraction` | 0,18 | Fração mínima estimada de área retiniana. |
| `fov.min_retained` | 0,90 | Fração mínima de pixels candidatos mantidos no maior componente. |
| `fov.margin` | 0,025 | Margem acrescentada ao recorte. |

`fov_mask` também exige que a caixa do maior componente tenha pelo menos 35% da largura e da altura da versão reduzida. Se essas condições não forem atendidas, o código considera o campo incerto. **Esse teste não é uma avaliação anatômica de completude do disco ou da mácula.**

## 3. Indicadores automáticos de qualidade

| Chave | Valor | O que tenta sinalizar |
| --- | ---: | --- |
| `quality.blur_min` | 35 | Baixa variação do operador Laplaciano, usada como indicação de desfoque. |
| `quality.dark_p50` | 55 | Mediana de cinza baixa, possível foto escura. |
| `quality.bright_p50` | 195 | Mediana de cinza alta, possível excesso de brilho. |
| `quality.contrast_min` | 65 | Diferença pequena entre percentis 95 e 5 de tons de cinza. |
| `quality.shade_min` | 35 | Variação elevada de uma estimativa suavizada da iluminação. |
| `quality.clip_fraction` | 0,025 | Fração de pixels próximos de saturação acima do limite. |
| `quality.glare_fraction` | 0,005 | Fração de pixels muito claros como candidata a reflexos. |
| `quality.rgb_deviation` | 0,10 | Distância máxima entre média RGB normalizada e uma referência de cor. |

As regras concretas estão em `flags`. `blur` ocorre se a variância do Laplaciano for menor que 35. `dark` usa a mediana abaixo de 55, `bright` acima de 195 e `low_contrast` a diferença entre percentis abaixo de 65. `uneven` é acionado quando a estimativa de variação de iluminação é maior que 35. `glare_candidate` considera pixels com os três canais acima de 245. `clipped` considera pixels com algum canal acima de 250. `color_candidate` mede desvio das médias RGB de uma referência configurada.

`review_reasons` trata desfoque, reflexo, saturação e campo incerto como motivos de revisão. No E04/E05 e no HYBRID, certas correções deixam de ser aplicadas quando há motivo de revisão. Essa escolha pode **proteger de correções indevidas** e também **bloquear correções úteis** quando um alerta for impreciso.

## 4. Filtros implementados

| Chave | Valor | Função |
| --- | ---: | --- |
| `filters.shade_strength` | 0,5 | Intensidade da correção de sombras. |
| `filters.shade_sigma_fraction` | 0,09 | Escala de suavização para estimar fundo de iluminação. |
| `filters.gain_min` e `gain_max` | 0,7 e 1,4 | Limites do ganho na correção de sombra. |
| `filters.gamma_fixed` | 0,95 | Ajuste de gama da política fixa antiga. |
| `filters.gamma_dark` | 0,85 | Ajuste para imagens identificadas como escuras. |
| `filters.gamma_bright` | 1,15 | Ajuste para imagens identificadas como claras demais. |
| `filters.clahe_rd` | 2,0 | Limite de contraste do CLAHE do perfil RD. |
| `filters.clahe_glaucoma` | 1,3 | Limite de contraste do CLAHE do perfil glaucoma. |
| `filters.clahe_grid` | 8 | Quantidade de blocos por lado do CLAHE. |
| `filters.clahe_blend_rd` | 0,65 | Mistura da imagem original e da versão com CLAHE para RD. |
| `filters.clahe_blend_glaucoma` | 0,35 | Mistura correspondente para glaucoma. |
| `filters.amd_rgb_target` | [0,70, 0,35, 0,15] | Referência de médias relativas dos canais R, G e B. |
| `filters.amd_gain_min` e `amd_gain_max` | 0,85 e 1,15 | Limites de ganho por canal no perfil DMRI. |
| `filters.amd_strength` | 0,5 | Intensidade final da correção RGB. |

**Correção de sombras:** `shade_correct` estima um fundo suavizado de iluminação, calcula um ganho limitado e o aplica apenas dentro da máscara.

**Gama:** `gamma_correct` usa uma tabela de 256 valores para clarear ou escurecer tons sem gerar novos detalhes. Um gama inferior a 1 clareia tons intermediários na implementação atual.

**CLAHE:** `clahe_lab` converte RGB para o espaço de cor LAB e ajusta o canal de luminosidade por regiões. Mistura o resultado com a luminosidade original. O comentário do código alerta que células próximas à borda podem incluir o fundo preto: isso merece teste visual.

**Correção RGB para DMRI:** `amd_rgb` estima médias dos três canais no interior da máscara, calcula ganhos limitados para aproximar a referência e aplica somente parte da correção. O próprio código informa que **não reproduz integralmente um artigo científico**.

As funções trabalham com operações determinísticas sobre pixels. **Não há restauração generativa nem reconstrução comprovada de lesões ausentes.**

## 5. Regras por perfil

**RD e glaucoma:** no modo fixo, usam CLAHE sempre que o campo é confiável. No modo adaptativo, só aplicam CLAHE se a avaliação atual acusar baixo contraste e não houver desfoque original nem motivos de revisão.

**DMRI:** no modo fixo, aplica o ajuste RGB se o campo for confiável. No modo adaptativo, aplica somente quando há candidato a ajuste de cor, não há saturação original e as condições de revisão permitem.

**Correção comum:** pode aplicar correção de sombra quando há iluminação irregular e ajuste de gama quando a imagem é classificada como escura ou clara demais, sujeito às regras de confiabilidade e revisão. A versão fixa E03 usa outra regra para as correções comuns.

## 6. Degradações artificiais utilizadas

Os testes geram alterações em três intensidades. No código, escurecimento multiplica a imagem por **0,7, 0,4 ou 0,25**. Contraste usa fatores **0,65, 0,35 ou 0,20** em torno da média. Desfoque gaussiano usa sigmas **1,5, 3,0 ou 4,5**. Ruído gaussiano usa desvios **5, 12 ou 20**. Sombra é um escurecimento gradual lateral. Reflexo é um círculo saturado cujo raio cresce com a intensidade.

Essas mudanças são úteis como teste controlado do algoritmo. **Não são simulações ópticas clinicamente validadas** de todas as falhas de uma câmera real.

## 7. Recomendações de manutenção

- Registrar sempre os valores originais e o commit antes de alterá-los.
- Isolar a alteração de **uma regra ou filtro por experimento**, comparando nas mesmas imagens.
- Evitar calibrar limiares com o conjunto reservado para verificação.
- Guardar imagens de exemplo com autorização, especialmente casos em que um filtro ajudou ou piorou.
- Medir o efeito do filtro sobre o reconhecimento das classes e, futuramente, dos diagnósticos confirmados, não só sobre aparência ou semelhança de pixels.
