# Limitações, vieses e afirmações que devemos evitar

## Por que a classificação atual ainda não decide a arquitetura final

**1. A classe da pasta não é um diagnóstico independente.** O Gondar tem quatro categorias de origem. Não está documentado que cada foto foi avaliada quanto à presença ou ausência das outras duas doenças. Portanto, a mesma rede de quatro classes não substitui os três classificadores planejados.

**2. Há relação entre características técnicas e rótulos.** O tamanho original é muito informativo sobre a classe. Além disso, as imagens podem ter diferenças de câmera, compressão, iluminação, edição anterior ou procedência. Redimensioná-las todas para 224 × 224 não remove necessariamente essas pistas.

**3. Não há identificadores de paciente.** O código agrupa nomes-base, mas não sabe quando duas imagens diferentes pertencem ao mesmo paciente ou olho. O mesmo indivíduo pode, em tese, aparecer em treinamento e teste sem ser detectado.

**4. Só há uma semente completa disponível.** O resultado do teste compara a inicialização 42. Não podemos calcular estabilidade entre três inicializações sem os arquivos 43 e 44.

**5. A seleção do melhor checkpoint segue a perda de validação.** Esse critério é válido se decidido antes, mas pode produzir ordem diferente da escolha por F1. Mudar o critério após ver o teste pode introduzir viés de seleção.

**6. O teste atual já foi consultado para propor alterações.** Se mexermos em filtros com base nesses resultados, esse mesmo teste deixará de funcionar como confirmação independente. A próxima confirmação precisa de outro conjunto ou protocolo externo pré-definido.

**7. Métricas de pixels não são métricas de diagnóstico.** PSNR, SSIM, MAE e recuperação após degradação ajudam a entender transformações. Não revelam necessariamente a preservação de microaneurismas, contornos do disco ou lesões da mácula.

**8. Benchmarks são de PC e poucos casos.** As medições de seis imagens e 18 execuções por política não cobrem inferência e não estimam tempo e memória do Raspberry Pi 4 em operação real.

**9. Indicadores de qualidade não têm avaliação independente.** O código marcou iluminação irregular em 89% das imagens originais da amostra. Sem avaliação humana de referência, não é possível dizer se o limiar está certo nem calcular quantos alertas foram incorretos.

## Onde a interpretação anterior precisou mudar

No início, a economia de tempo e os ganhos de estabilidade favoreceram a recomendação de uma arquitetura simples. Essa recomendação foi **revisada** porque os indicadores de imagem não respondiam à pergunta de classificação. Depois, o primeiro treinamento exploratório favoreceu ALWAYS3, mas os metadados mostraram forte confundimento com resolução e uma fragilidade em glaucoma. Não é correto substituir um viés pela preferência oposta.

A interpretação atual separa:

- **Fato:** ALWAYS3 alcançou o melhor F1 macro publicado para as quatro pastas, com a semente 42.
- **Fato:** a base tem resoluções fortemente associadas aos rótulos.
- **Interpretação:** o desempenho pode refletir também diferenças de aquisição e origem.
- **Hipótese:** filtros específicos podem ajudar algumas tarefas, enquanto regras adaptativas podem evitar alterações prejudiciais.
- **Proposta:** testar a hipótese em bases com controles e diagnósticos adequados.

## Frases que não devem aparecer em relatório científico ou apresentação

- "A IA identifica DMRI com 100% de precisão clínica."
- "ALWAYS3 é a melhor arquitetura do OIO+."
- "O HYBRID não funciona."
- "Os 34.200 registros equivalem a 34.200 pacientes."
- "A rede provou que aprendeu glaucoma."
- "A arquitetura atende ao Raspberry Pi porque processa imagens em 89 ms no computador."

Substitua por afirmações delimitadas, com número de imagens, origem dos rótulos, hardware, semente e limitações.

## Ética, dados e reprodutibilidade

- Evitar publicar imagens clínicas ou dados de identificação sem autorização de uso e compartilhamento.
- Guardar hash e proveniência de datasets, configurações e resultados, quando permitido.
- Não ajustar o conjunto de teste repetidamente até atingir um resultado desejado.
- Para uso clínico real, solicitar avaliação de quem tenha competência para estabelecer rótulos e critérios de exclusão de captura.
