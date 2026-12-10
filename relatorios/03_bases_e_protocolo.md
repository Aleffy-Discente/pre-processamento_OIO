# Base Gondar, rótulos e desenho dos estudos

## O que há na base

Os metadados publicados identificam **3.848 arquivos catalogados**. Após o descarte de cópias exatas por SHA-256 no estudo multiclasse, restaram **3.844 registros únicos**. A divisão foi:

| Classe de origem | Treino | Validação | Teste | Total |
| --- | ---: | ---: | ---: | ---: |
| Normal | 777 | 167 | 167 | 1.111 |
| RD | 841 | 180 | 180 | 1.201 |
| Glaucoma | 705 | 151 | 151 | 1.007 |
| DMRI | 367 | 79 | 79 | 525 |
| **Total** | **2.690** | **577** | **577** | **3.844** |

As categorias vieram de pastas de origem. Uma imagem da pasta glaucoma **não é automaticamente negativa** para RD ou DMRI. O manifesto clínico `data/metadata/diagnostic_manifest.csv` não contém rótulos binários confirmados, identificadores de paciente ou fontes de anotação preenchidas. Portanto, é apropriado usar os rótulos para uma **classificação exploratória de quatro classes**, mas não para calcular sensibilidade clínica independente de cada doença.

## Como as imagens foram separadas

O código remove cópias exatas pela assinatura SHA-256 e coloca arquivos com mesmo nome-base **dentro da mesma classe** no mesmo grupo. Os grupos são distribuídos em aproximadamente 70% treino, 15% validação e 15% teste. **Esse agrupamento não substitui identificadores de paciente**. Duas fotos do mesmo olho, com nomes diferentes, podem continuar espalhadas pelas divisões.

As políticas usam exatamente as mesmas divisões e sementes. O modelo é MobileNetV3-Small, pesos iniciais ImageNet, entrada de **224 × 224**, até **8 épocas**, lote **4**, taxa de aprendizado **0,0001**, e seleção do checkpoint pela **menor perda de validação**. A arquitetura compartilha a MobileNet entre três vistas e faz média dos quatro valores de saída de cada vista. COMMON repete a mesma vista três vezes para manter o formato do experimento, embora essa repetição possa ser evitada na inferência final.

## Experimentos de imagem anteriores

O conjunto de exploração do estudo sintético utilizou 100 imagens originais. Para cada uma, foram criadas versões com seis tipos de problema artificial, em três intensidades, além da foto sem alteração. Isso dá **1.900 entradas**, que geraram **34.200 registros** quando repetidas para seis políticas e três perfis. Esses registros não equivalem a 34.200 pacientes ou 34.200 fotos independentes.

## O problema da resolução

O cruzamento dos metadados de **toda a base** mostra:

| Tamanho original | Quantidade | Classes presentes |
| --- | ---: | --- |
| 256 × 256 | 600 | Todas glaucoma |
| 300 × 300 | 511 | Todas DMRI |
| 512 × 512 | 2.478 | Normal, RD e glaucoma |

Um método simples que consulta **somente o tamanho original da imagem** alcançou **63,60% de acurácia** no conjunto de teste de 577 imagens. O código aprende a associação entre tamanho e classe no treino e a aplica no teste. É um teste de confundimento da base, não um método médico.

No teste de 577 imagens, 91 fotografias de 256 × 256 são glaucoma e 78 de 300 × 300 são DMRI. Os três modelos acertaram **todas essas 169 fotografias**. O acerto não demonstra que reconheceram lesões. As diferenças de aquisição ou fonte podem fornecer pistas visuais correlacionadas com a classe.

## O que um estudo melhor deve fazer

- Verificar se as imagens têm múltiplas versões do mesmo paciente, olho ou captura, mesmo quando nome e hash diferem.
- Encontrar dados de origem e condições de aquisição; não basta redimensionar tudo a 224 × 224, porque características técnicas da fonte podem permanecer visíveis.
- Comparar as políticas **dentro de subconjuntos comparáveis**, sem misturar classes com origem completamente exclusiva. Onde não houver todas as doenças em condições semelhantes, declarar que a comparação é inviável com essa base.
- Reservar um teste externo com rótulos independentes e, se possível, grupos por paciente.

## Conclusão metodológica

O Gondar continua útil para desenvolver o código, detectar problemas e levantar hipóteses. **Não basta para validar a triagem clínica das três doenças nem para escolher de forma definitiva o pré-processamento.**
