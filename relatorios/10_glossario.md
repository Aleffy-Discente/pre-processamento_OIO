# Glossário para retomar o projeto

| Termo | Explicação simples |
| --- | --- |
| Retinografia | Fotografia da parte interna do olho, onde aparece a retina. |
| Pré-processamento | Preparação da fotografia antes de entregá-la a um modelo de inteligência artificial. |
| Campo retiniano ou FOV | Parte da imagem onde a retina aparece; pode haver bordas pretas fora dela. |
| Retinopatia diabética ou RD | Alterações na retina associadas ao diabetes. |
| Glaucoma | Doença que pode causar danos ao nervo óptico. |
| DMRI | Degeneração macular relacionada à idade, que afeta a região central da retina. |
| COMMON | Nome do método que usa uma preparação compartilhada e não cria tratamento específico diferente para cada doença. |
| HYBRID | Método híbrido: faz a preparação compartilhada e só aplica cada tratamento específico quando certas condições da foto são atendidas. |
| ALWAYS3 | Método que gera três versões específicas de cada foto sempre que o campo retiniano é considerado confiável. O nome não significa que as versões sejam ideais ou clinicamente comprovadas. |
| GEOMETRY | Método que prepara o formato e o enquadramento sem realce fotométrico. |
| CLAHE | Operação que aumenta contraste em pequenas regiões da foto. |
| Gama | Forma controlada de clarear ou escurecer tons da imagem. |
| Ajuste RGB | Alteração da relação entre vermelho, verde e azul. |
| Flag de qualidade | Aviso automático de possível problema, como desfoque ou iluminação irregular. Não equivale a avaliação clínica. |
| Modelo | Programa treinado para encontrar padrões e atribuir uma categoria a uma imagem. |
| MobileNetV3-Small | Tipo de rede de IA relativamente leve usado no estudo exploratório. |
| Treino | Etapa na qual o modelo ajusta seus parâmetros com exemplos conhecidos. |
| Validação | Conjunto separado usado para escolher ajustes durante o desenvolvimento. |
| Teste | Conjunto reservado para estimar desempenho de um método já escolhido. |
| Semente | Número que controla certas escolhas aleatórias no treinamento. Repetir com sementes diferentes ajuda a medir estabilidade. |
| Acurácia | Percentual total de imagens classificadas corretamente. Pode esconder mau desempenho em uma classe específica. |
| Sensibilidade ou recall | Entre as imagens que realmente pertencem a uma classe, quantas foram reconhecidas como dessa classe. Na triagem binária, indica a fração de doentes identificados. |
| Precisão | Entre as imagens previstas como de uma classe, quantas realmente pertencem a ela. |
| F1 | Resumo que combina precisão e sensibilidade. |
| F1 macro | Média do F1 de cada classe, dando o mesmo peso às quatro classes, mesmo com quantidades diferentes. |
| Acurácia balanceada | Média das sensibilidades das classes, sem deixar a classe maior dominar o resultado. |
| AUC | Medida de separação entre classes ao variar o ponto de decisão. |
| Intervalo de confiança | Faixa que expressa incerteza de uma medida sob um método estatístico; não corrige problemas de dados ou rótulos. |
| SSIM | Medida de semelhança estrutural entre duas imagens. |
| MAE | Diferença média absoluta dos valores dos pixels. |
| P95 | Valor abaixo do qual ficaram aproximadamente 95% das medições observadas. |
| Resolução | Quantidade de pixels em largura e altura. Pode refletir a origem do arquivo. |
| Confundimento | Quando uma característica, como o tamanho original da imagem, ajuda a prever a classe sem representar necessariamente a doença. |
| Vazamento de dados | Quando informações muito relacionadas aparecem em treino e teste, tornando o teste excessivamente fácil. |
| Inferência | Etapa em que um modelo já treinado recebe uma foto e produz uma previsão. |
| Raspberry Pi 4 | Computador pequeno previsto como equipamento de execução do OIO+. A unidade informada tem 2 GB de RAM. |
| VRAM | Memória da placa de vídeo usada pelo treinamento ou inferência em GPU. |
