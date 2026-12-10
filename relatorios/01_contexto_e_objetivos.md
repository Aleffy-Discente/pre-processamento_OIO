# Contexto, finalidade e perguntas de pesquisa

## Qual é o problema?

O OIO+ estuda o uso de uma câmera de retina de baixo custo e de modelos de inteligência artificial para apoiar a triagem de três condições: retinopatia diabética, glaucoma e degeneração macular relacionada à idade, aqui abreviada como DMRI. A foto do fundo do olho é uma **retinografia**.

A captura pode variar em brilho, contraste, reflexos, foco, cor e enquadramento. O pré-processamento prepara essa foto para um modelo de classificação. Entretanto, **um filtro pode realçar detalhes úteis e também aumentar ruído ou alterar estruturas**. O efeito de tornar a imagem visualmente agradável não comprova melhora na classificação.

O hardware-alvo informado pela equipe é **Raspberry Pi 4 Model B com 2 GB de RAM**. Parte do material anterior menciona Raspberry Pi 5. A versão real do equipamento deve prevalecer no planejamento de desempenho. Os benchmarks publicados foram executados em Windows e não substituem um teste no aparelho.

## O que cada tarefa observa

| Área | Exemplos de informação visível na retina | Cuidado no processamento |
| --- | --- | --- |
| Retinopatia diabética | Pequenos pontos hemorrágicos, vasos, exsudatos e outras lesões | Evitar apagar detalhes pequenos e confundir ruído com lesão. |
| Glaucoma | Região do nervo óptico, contornos do disco e da escavação | Preservar forma, limites e proporções. |
| DMRI | Região central da retina, drusas e alterações de cor e pigmentação | Preservar textura e sinais cromáticos. |

Esta tabela explica **por que faz sentido investigar** tratamentos diferentes. Não comprova que os filtros escolhidos sejam os melhores para cada doença.

## Perguntas científicas separadas

1. O controle de qualidade identifica imagens que exigem nova captura ou revisão?
2. Um filtro melhora a recuperação frente a uma degradação artificial? Esse é um teste de imagem, não um teste clínico.
3. Um filtro melhora a previsão do modelo na tarefa de interesse? Essa é a pergunta diagnóstica.
4. O ganho se mantém fora da base de treinamento, sem depender de resolução ou origem da fotografia?
5. O custo completo cabe no Raspberry Pi 4, junto com câmera e sistema operacional?

## Premissas de implementação

- Processar a etapa geométrica e as correções comuns **uma vez** é razoável sempre que as três tarefas precisarem da mesma saída nessa etapa. Repetir operações idênticas é custo evitável.
- Produzir **três versões específicas** pode ser útil, mas exige comprovação de benefício por doença.
- A decisão de aplicar filtros deve depender de características da imagem, e **não** da classe conhecida do conjunto de testes.
- Uma imagem inadequada para análise pode exigir **nova captura**. Corrigir brilho não recupera informação totalmente perdida por desfoque intenso ou saturação.
- O sistema final deverá separar pré-processamento e execução dos modelos para conhecer o custo de cada etapa.

## Metas e status

A configuração atual registra metas de referência **sensibilidade de 90% e F1 de 85%** para a avaliação clínica proposta, com critérios mínimos para os conjuntos de validação e teste. São metas da configuração, **não resultados atingidos em validação clínica**. A documentação anterior do projeto também citou tempo-alvo de até três segundos por condição e memória de inferência de até 512 MB, mas o fluxo completo não foi medido no hardware real.

## O que ainda não existe como evidência

Não há, nos resultados examinados, uma comparação validada de **três modelos binários independentes**, um para cada doença, com rótulos de presença e ausência confirmados. O estudo mais recente classifica **quatro pastas** com uma rede de quatro saídas. Não converter essa diferença em diagnóstico é uma decisão metodológica essencial.
