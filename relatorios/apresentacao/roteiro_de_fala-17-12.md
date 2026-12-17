# Roteiro didático: resultados da semana (16/12)

**Deck:** [OIO+ · Pré-processamento: resultados da semana](https://canva.link/la3qq6xmbk4kcf4) (os mesmos 10 slides).
**Público:** bolsistas do COMPET de outras frentes (hardware, validação, documentação, otimização do modelo). Todo mundo conhece as doenças; o que precisa ficar claro é o que a trilha de pré-processamento testou e o que descobriu.
**Duração:** uns 15 a 20 minutos.
**Tom:** conversa, didático.

Os quadros **"Conceito"** são para falar na primeira vez que o termo aparece. Não precisa ler palavra por palavra: é a ideia que importa. Se o tempo apertar, pule os conceitos marcados como *(opcional)*.

---

## Slide 01. Capa

Pessoal, eu sou da trilha de pré-processamento. Hoje vou mostrar o que a gente descobriu essa semana, mas explicando os conceitos no caminho, porque cada um aqui está numa frente diferente e nem todo mundo vive esses termos no dia a dia.

> **Conceito: pré-processamento.** É tudo o que a gente faz com a foto da retina antes de entregar para a IA: ajustar o brilho, melhorar o contraste, cortar a borda preta, redimensionar. É como arrumar a foto antes de mandar para alguém analisar. A pergunta da minha trilha é: qual jeito de preparar a foto faz a IA acertar mais, gastando menos?

A gente comparou três jeitos de preparar a foto, que têm nomes em inglês por causa do código:

> **Conceito: COMMON, HYBRID e ALWAYS3.**
> - **COMMON** ("comum"): prepara todas as fotos do mesmo jeito, um ajuste básico só. É o mais simples.
> - **HYBRID** ("híbrido"): faz o ajuste básico e depois olha a foto. Se ela está escura, sem contraste ou com algum problema, aplica um filtro extra; se está boa, deixa como está. É o que decide caso a caso.
> - **ALWAYS3** ("sempre três"): depois do ajuste básico, cria sempre três versões da foto, uma realçada para cada doença (retinopatia, glaucoma e DMRI). É o mais caprichado e o mais caro.
>
> Analogia: é como mandar roupa para a lavanderia. COMMON lava tudo no mesmo ciclo. HYBRID separa só as peças que precisam de tratamento especial. ALWAYS3 lava cada peça três vezes, uma em cada programa.

Essa semana a gente respondeu três perguntas: esses três jeitos realmente se diferenciam? Cortar a foto no disco óptico ajuda a achar glaucoma? E o modelo funciona em fotos de lugares que ele nunca viu?

---

## Slide 02. As três políticas empatam no Gondar

Semana passada eu mostrei o ALWAYS3 na frente. Só que aquilo era uma rodada só. Essa semana a gente repetiu o treino três vezes.

> **Conceito: modelo de IA e treino.** O modelo é um programa que aprende olhando muitos exemplos. A gente mostra milhares de fotos já com a resposta ("essa é glaucoma", "essa é normal") e ele vai ajustando seus parâmetros até acertar. Isso é o treino. Depois a gente testa com fotos que ele nunca viu, para ver se aprendeu mesmo ou só decorou.

> **Conceito: semente.** O treino tem um pouco de sorte: a ordem em que as fotos aparecem e o ponto de partida do modelo são sorteados. A semente é o número que fixa esse sorteio. Treinar com três sementes é como jogar a mesma partida três vezes: se um time ganha as três, é melhor mesmo; se cada vez ganha um, é empate.

> **Conceito: F1.** É uma nota de 0 a 100 que resume o quanto o modelo acerta, dando o mesmo peso a cada doença, mesmo que uma tenha mais fotos que outra. Quanto maior, melhor. *(Não precisa entrar na fórmula.)*

O resultado: HYBRID ficou com 93,3, COMMON com 92,9 e ALWAYS3 com 92,6. Olhem o gráfico: cada barrinha é a faixa entre a pior e a melhor das três rodadas, e elas se sobrepõem. A diferença entre os três jeitos é menor que a diferença entre duas rodadas do mesmo jeito. Ou seja, é empate. Aquela vantagem do ALWAYS3 da semana passada era sorte da rodada.

> **Conceito: Gondar.** É a base de fotos que a gente usava até agora, com quatro pastas: normal, retinopatia, glaucoma e DMRI.

---

## Slide 03. O problema real é o glaucoma em 512 × 512

Quando a gente olha onde o modelo erra, 81% dos erros são a mesma coisa: confundir glaucoma com normal. Retinopatia e DMRI ele acerta quase tudo.

E aqui tem uma pegadinha. No Gondar, todas as fotos de 256 × 256 pixels são de glaucoma; nenhuma foto normal tem esse tamanho. Então o modelo aprendeu um atalho: "foto pequena, é glaucoma". Ele acerta quase 100% dessas fotos sem precisar olhar o olho.

> **Analogia:** é como um aluno que descobre que todas as questões com resposta "C" estão em folha amarela. Ele tira nota alta sem saber a matéria.

Quando a foto de glaucoma tem o mesmo tamanho das normais, 512 × 512, o atalho some. Aí o acerto cai e fica instável, entre 31% e 74% dependendo da rodada. Esse é o número que mostra a dificuldade real. Foi por isso que a gente foi atrás de duas coisas: o recorte do disco óptico e testar em outras bases.

---

## Slide 04. O detector de disco funciona

> **Conceito: disco óptico e escavação.** O disco óptico é aquela região clara e arredondada na foto da retina, onde o nervo óptico sai do olho. No meio dele existe uma área mais funda, a escavação. No glaucoma a escavação aumenta. O oftalmologista olha a relação entre o tamanho da escavação e o do disco. Então a ideia foi: em vez de mostrar a foto inteira, recortar só o disco, para o modelo ver esse detalhe de perto.

Para recortar, primeiro um programa precisa achar o disco na foto. É isso que a gente chama de detector. Testamos ele em 1.200 fotos de uma base chamada REFUGE, em que especialistas marcaram à mão onde está o disco. O detector achou certo em 97,3% delas.

> **Conceito: Canon e Zeiss.** São fabricantes de retinógrafo, a câmera que tira a foto da retina. Cada fabricante gera fotos um pouco diferentes: cor, brilho, nitidez, tamanho. Isso importa porque um modelo que só viu fotos de uma câmera pode se perder com fotos de outra. É como alguém que só viu fotos tiradas com iPhone estranhar uma foto de câmera profissional.

O detector acertou igual nas duas câmeras e igual em olhos com e sem glaucoma. Custa uns 114 milissegundos por foto no computador. Então o detector não é o problema.

---

## Slide 05. Dentro do REFUGE, o recorte ajuda muito

Aqui o modelo responde uma pergunta só: é glaucoma ou não é?

> **Conceito: AUC.** É uma nota de 0,5 a 1 que mede o quanto o modelo consegue separar doentes de saudáveis. A analogia: pegue um doente e um saudável ao acaso. A AUC é a chance de o modelo dar uma nota de "suspeita" maior para o doente. **0,5 é cara ou coroa**, o modelo não sabe nada. **1 é perfeito.** Na prática, de 0,7 a 0,8 é razoável, de 0,8 a 0,9 é bom, acima de 0,9 é muito bom.

Com a foto inteira, a AUC ficou em 0,72. Com o recorte do disco, subiu para 0,92 e 0,93. A linha tracejada é uma referência: é a medida que os especialistas usam, a relação escavação/disco, calculada nas marcações feitas à mão. A linha é o quanto acertaríamos usando a medida que o médico usa, claro, com as marcações perfeitas. Com o recorte, o modelo empata com ela.

---

## Slide 06. O estudo multibase

Até aqui, o modelo treinava e era testado com fotos da mesma base. Isso é como estudar e fazer a prova com o mesmo professor: você se acostuma com o jeito dele. No mundo real, o OIO+ vai ver fotos de outras câmeras, outras clínicas, outras pessoas.

> **Conceito: base de dados e teste externo.** Uma base é um conjunto de fotos de um lugar, com as respostas. Teste externo é testar o modelo numa base que ele nunca viu no treino. É a prova com professor novo.

Então a gente fez assim: para glaucoma temos quatro bases, REFUGE, ORIGA, G1020 e PAPILA. Treina com três e testa na quarta. Depois roda, até cada base ser a prova uma vez. É isso que o desenho do slide mostra. Para retinopatia, as bases são IDRiD e Messidor-2. Para DMRI só temos uma base, o ADAM, então ali não dá para fazer teste externo de verdade.

---

## Slide 07. Em acerto, as políticas empatam de novo

Na AUC, os três jeitos de preparar a foto ficam praticamente iguais em cada doença: DMRI em torno de 0,93, retinopatia em torno de 0,78 e glaucoma em torno de 0,66.

Onde aparece diferença é no falso negativo. Para entender, três conceitos rápidos:

> **Conceito: falso negativo e falso positivo.** Falso negativo é o doente que o modelo diz que está saudável: a pessoa vai embora sem tratamento. Falso positivo é o saudável que o modelo manda investigar: gera um exame a mais. Numa triagem, o falso negativo é o erro grave; o falso positivo é um incômodo.

> **Conceito: sensibilidade.** É a porcentagem de doentes que o modelo pega. Sensibilidade de 95% quer dizer que, de cada 100 doentes, ele pega 95 e deixa passar 5.

> **Conceito: limiar.** O modelo não responde "sim" ou "não"; ele dá uma nota de suspeita. O limiar é a nota de corte a partir da qual a gente diz "encaminhar". Limiar baixo pega mais doentes, mas também alarma mais saudáveis. Analogia: o detector de metal do aeroporto. Se você deixa ele muito sensível, apita até com o botão da calça. A gente ajustou o limiar para pegar 95% dos doentes.

Com esse ajuste, na retinopatia o COMMON deixou passar 639 casos, o HYBRID 500 e o ALWAYS3 419, somando todas as rodadas. Então os filtros extras ajudam a não perder retinopatia em fotos de outras clínicas.

---

## Slide 08. Em custo, o HYBRID é o mais barato

O equipamento do OIO+ roda num computador pequeno, um Raspberry Pi. Então não basta acertar: tem que ser leve. Medimos quanto tempo cada jeito leva para preparar uma foto, comparado com o COMMON.

O HYBRID custa entre 0,8 e 0,96 vez o COMMON, um pouco menos, porque ele pula os filtros quando a foto já está boa. O ALWAYS3 custa de 1,2 a 1,7 vez, porque faz três versões de toda foto. E qualquer jeito com recorte do disco custa de 2,8 a 4,7 vezes, por causa do detector. Lembrando que isso foi medido no computador; no Raspberry Pi ainda vamos medir.

---

## Slide 09. Glaucoma não generaliza entre bases

Esse é o achado mais importante da semana.

> **Conceito: generalizar.** É funcionar bem em fotos diferentes das que o modelo viu no treino. Um modelo que generaliza aprendeu a doença; um que não generaliza aprendeu o jeito das fotos de uma base.

Quando o glaucoma é testado numa base que o modelo não viu, a AUC fica em 0,76 no REFUGE, 0,73 no ORIGA, 0,67 no PAPILA e 0,51 no G1020. Esse último é cara ou coroa. A barra laranja é com o recorte do disco: só ajudou no PAPILA, de 0,67 para 0,73. Nas outras, nada.

Então aquele ganho enorme do recorte dentro do REFUGE, do slide 5, não se repete quando a prova é com professor novo. O problema do glaucoma hoje não é o jeito de preparar a foto; é que o modelo ainda não aprendeu glaucoma de um jeito que vale para qualquer câmera.

---

## Slide 10. Conclusão

Resumindo:

- **Usar o HYBRID.** Acerta igual aos outros, é o mais barato e perde menos retinopatia que o COMMON.
- **O recorte do disco fica para depois.** Funciona dentro de uma base, mas entre bases não paga o custo de 3 a 5 vezes mais.
- **Precisamos de mais dados de glaucoma**, de várias câmeras, para o modelo generalizar. Se alguém de outra frente souber de bases com glaucoma, me avisa.
- **Falta medir no Raspberry Pi 4**, que é onde o custo de verdade aparece. Isso conversa com quem está no hardware.

É isso. Perguntas?

---

## Se perguntarem

- **"Então o HYBRID é o melhor em tudo?"** Não. No glaucoma entre bases ele perdeu um pouco mais de casos que o COMMON (85 contra 68, de quase 1.900 doentes, somando todas as rodadas). A escolha dele vem do custo e da retinopatia. No glaucoma, os três estão ruins do mesmo jeito.
- **"Por que o G1020 deu cara ou coroa?"** Ainda não sabemos. Pode ser a base, os rótulos ou o modelo. É um dos próximos passos.
- **"Isso já é diagnóstico?"** Não. São testes de pré-processamento, para escolher o caminho.
- **"Semana passada o HYBRID não era mais lento?"** Era, no Gondar. Nas outras bases ele pulou filtros em mais fotos e ficou mais leve. O número que decide é o do Raspberry Pi.
