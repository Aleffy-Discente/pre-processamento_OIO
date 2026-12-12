# Roteiro de fala da apresentação do OIO+

**Data dos resultados:** 9 de dezembro de 2026.
**Público:** orientador e bolsistas de diferentes frentes.
**Tom:** conversa informal e didática. **Duração sugerida:** aproximadamente 12 a 18 minutos, dependendo das perguntas.

A apresentação usa somente resultados exploratórios. Quando disser "acerto", explique que se trata de classificação de pastas do Gondar e não de confirmação clínica das doenças.

---

## Slide 01. O que os testes da retina nos ensinaram

**Fala sugerida:**

Pessoal, hoje a ideia é mostrar onde o trabalho de pré-processamento chegou e o que ainda falta descobrir. Pré-processamento é só o nome que a gente usa para preparar uma foto da retina antes de entregá-la à inteligência artificial. A gente comparou três maneiras de fazer essa preparação. Vou mostrar os números de forma simples, mas principalmente o que eles significam e o que não significam. O principal ponto é que já temos um experimento funcionando, só que ainda não é uma validação de diagnóstico médico. No final, queria discutir com vocês como conseguir dados melhores e o que faz sentido priorizar.

---

## Slide 02. Por que preparar a foto da retina?

**Fala sugerida:**

Uma foto da retina nem sempre sai igual à outra. Às vezes está escura, tem reflexo ou perdeu contraste. O nosso trabalho é tentar deixar a imagem adequada para a análise automática. Só que isso tem um cuidado: mexer demais também pode atrapalhar. Um filtro pode clarear uma área e, ao mesmo tempo, apagar um detalhe pequeno ou aumentar ruído. Por isso o objetivo não é simplesmente deixar a foto bonita. É preparar a foto sem prejudicar aquilo que o modelo precisa enxergar. Algumas fotos muito ruins podem precisar ser feitas de novo, porque nenhum filtro recupera uma informação que desapareceu por completo.

---

## Slide 03. Três formas de preparar a mesma foto

**Fala sugerida:**

Aqui estão as três opções, e os nomes são só apelidos usados no código. COMMON, que significa comum, prepara a foto de um jeito só para todas as análises. HYBRID é o método híbrido: ele faz essa mesma preparação comum, verifica alguns sinais da foto, como brilho e contraste, e só usa um filtro específico quando as regras deixam. ALWAYS3 significa algo como sempre três: depois da parte comum, ele cria três versões da foto, uma voltada para retinopatia diabética, outra para glaucoma e outra para degeneração macular. Importante: o nome não quer dizer que conseguimos criar as três fotos perfeitas. São três versões com os filtros que escolhemos até agora. A comparação serve justamente para descobrir se vale a pena fazer isso.

---

## Slide 04. Como fizemos o teste com inteligência artificial?

**Fala sugerida:**

No banco de imagens chamado Gondar, tínhamos 3.848 arquivos catalogados. Depois de retirar quatro cópias exatas, ficaram 3.844 imagens. A gente separou parte delas para treinamento, outra parte para escolher os ajustes do treinamento e 577 para teste. Para comparar os métodos, usamos o mesmo tipo de inteligência artificial e as mesmas imagens de teste. Uma coisa que eu preciso explicar bem: por enquanto o modelo escolhe entre quatro grupos da base, normal, retinopatia diabética, glaucoma e degeneração macular. Isso é diferente de ter três modelos médicos que avaliam separadamente se cada doença está presente. Também só temos os resultados completos de um início de treinamento, chamado semente 42. Então é uma comparação inicial, não a resposta final.

---

## Slide 05. Quem se saiu melhor no teste?

**Fala sugerida:**

Agora o resultado que todo mundo quer saber. Usamos uma pontuação chamada F1 macro, mas não precisa decorar esse nome. Ela junta dois tipos de acerto e dá o mesmo peso aos quatro grupos, mesmo que um grupo tenha mais fotos que outro. Nessa pontuação, o método de três versões fixas, ALWAYS3, ficou em primeiro com 94,54. O COMMON teve 93,66 e o híbrido teve 93,18. A diferença é pequena. Então não é correto dizer que um método é definitivamente melhor com base nisso. O que podemos dizer é que, nesta rodada e nesta base, os três filtros fixos tiveram o melhor resultado. Agora precisamos entender se esse resultado se repete e se não foi ajudado por características da própria base.

---

## Slide 06. Em quantas fotos cada método acertou?

**Fala sugerida:**

Se a pontuação anterior ficou abstrata, aqui está o que aconteceu em número de fotos. Das 577 imagens reservadas para o teste, o ALWAYS3 acertou 543. O COMMON acertou 538 e o híbrido 533. Ou seja, o primeiro acertou dez fotos a mais que o último. É uma diferença real neste arquivo de teste, mas é pequena em relação ao conjunto inteiro. E tem uma questão muito importante: a resposta certa que usamos foi o nome da pasta de onde a foto veio. Então não podemos apresentar esses números como se a IA tivesse feito um exame médico validado. A próxima parte explica por que essa distinção importa tanto.

---

## Slide 07. Descobrimos um problema na base de fotos

**Fala sugerida:**

Esse foi o alerta mais importante que apareceu quando olhamos os metadados. Na base inteira, todas as 600 imagens que têm tamanho 256 por 256 vieram da pasta glaucoma. E todas as 511 que têm tamanho 300 por 300 vieram da pasta de degeneração macular. Então parte da resposta pode estar escondida no tipo de arquivo e não necessariamente nas alterações da retina. Fizemos até uma regra bem simples que olha só o tamanho original e ela acertou cerca de 64 por cento do teste. Isso não quer dizer que nossa inteligência artificial use apenas o tamanho, mas prova que a base deixa uma pista muito forte. A gente precisa controlar isso antes de confiar nos resultados altos.

---

## Slide 08. O alerta aparece no glaucoma

**Fala sugerida:**

Aqui a diferença fica bem clara. Quando olhamos só as 42 fotos de glaucoma com tamanho original de 512 por 512, o ALWAYS3 acertou 21. O COMMON acertou 16 e o híbrido 17. Ou seja, mesmo o melhor método acertou só metade desse grupo. Já nas 91 fotos de glaucoma de 256 por 256, os três modelos acertaram todas. Isso pode ser sinal de que o grupo de fotos de um tamanho é muito diferente do outro. Não é prova do que o modelo está olhando internamente, mas é um alerta forte. Se a gente mostrasse só o percentual geral de glaucoma, esse problema passaria despercebido. Precisamos testar com dados mais comparáveis e, no futuro, com fotos de outra origem.

---

## Slide 09. Quanto tempo leva para preparar a foto?

**Fala sugerida:**

Também medimos o custo de preparar as fotos. Aqui milissegundo é um pedacinho de segundo. O método comum levou por volta de 53 milissegundos na mediana. O híbrido, 66. E o ALWAYS3, 89. Então fazer três versões fixas custa mais tempo, como esperávamos. Só que esse teste foi pequeno: seis fotos, três repetições cada, e tudo em um computador com Windows. A gente ainda não incluiu o tempo da inteligência artificial nessa medição. E o equipamento que importa para o projeto é o Raspberry Pi 4 com 2 gigabytes de memória. Então esses números são úteis para comparar a preparação, mas não servem para dizer que o sistema final já cabe no prazo.

---

## Slide 10. Qual método merece continuar no projeto?

**Fala sugerida:**

Eu não descartaria nenhum dos três agora. O COMMON é o mais simples e barato. O híbrido tenta evitar filtros que não são necessários, só que suas regras ainda podem estar impedindo correções que ajudariam. O ALWAYS3 foi o que mais acertou no teste atual, mas gasta mais tempo e pode alterar uma imagem mesmo quando ela já está boa. A pergunta de pesquisa não é qual método eu acho mais bonito ou simples. É qual realmente ajuda os modelos a reconhecer as doenças, com tempo e memória aceitáveis no equipamento. Por isso, por enquanto, o ALWAYS3 fica como referência de pontuação, o COMMON como referência de simplicidade, e o híbrido continua como candidato a melhorar.

---

## Slide 11. O que ainda não podemos afirmar

**Fala sugerida:**

Para ninguém sair daqui com uma impressão errada, tem quatro cuidados. Primeiro, as categorias do Gondar não comprovam três diagnósticos separados. Segundo, só está publicado um dos três treinos que queríamos comparar. Terceiro, vimos que tamanho e origem das fotos podem facilitar muito os acertos, o que atrapalha medir se o modelo realmente reconhece doença. E quarto, ainda não medimos os três modelos rodando no Raspberry Pi. Então seria exagero dizer que o OIO+ já faz um diagnóstico com 94 por cento de acerto. O que temos é um teste exploratório promissor para estudar processamento, com problemas importantes que agora sabemos onde atacar.

---

## Slide 12. O próximo experimento deve ser mais justo

**Fala sugerida:**

Eu proponho quatro passos. Primeiro, terminar ou localizar os treinamentos com outros dois inícios diferentes. Isso ajuda a ver se a ordem dos métodos muda por acaso. Segundo, revisar quais fotos são comparáveis e quais podem ser cópias ou vir da mesma pessoa. Também precisamos controlar aquela pista do tamanho original. Terceiro, passar para bases que informem de verdade se cada doença está presente ou ausente, para testar as três análises separadamente. E quarto, colocar tudo para funcionar no Raspberry Pi 4 e medir tempo e memória de ponta a ponta. Eu deixaria a criação de filtros novos para depois de resolver os dados. Se a base continuar dando pistas erradas, um filtro novo pode aumentar a pontuação sem melhorar a análise real.

---

## Slide 13. O que precisamos decidir juntos?

**Fala sugerida:**

Para fechar, eu queria mais uma discussão com vocês do que uma votação entre os três métodos. Os testes mostraram que o sistema funciona e que conseguimos medir as diferenças. Mas também mostraram que precisamos de dados melhores para confiar no que o modelo aprende. A primeira pergunta é onde conseguimos imagens com informações confirmadas sobre cada doença. A segunda é se alguém da equipe pode nos ajudar a identificar imagens da mesma pessoa ou da mesma câmera, para que a comparação seja mais justa. A terceira é organizar o teste no Raspberry Pi 4. Minha sugestão é seguir com os três métodos como candidatos até ter essas respostas. A ideia não é defender o híbrido, o comum ou o de três versões: é escolher a opção que funcionar melhor de verdade.

---

## Respostas curtas para perguntas prováveis

**Por que o método que usa três filtros ganhou?** Ainda não sabemos o mecanismo. Ele fez mais acertos neste conjunto, mas há diferenças fortes entre tamanhos e fontes das fotos. Precisamos de um teste que controle isso.

**O híbrido foi descartado?** Não. As regras atuais podem impedir filtros úteis. Vamos testar se esse comportamento melhora sem prejudicar as imagens boas.

**O modelo acertou 100% de DMRI?** Acertou todas as 79 fotos da classe de origem DMRI no teste da semente 42. Isso não significa sensibilidade clínica de 100%. A resolução de muitas dessas fotos é exclusiva da classe.

**Por que não usar sempre o método mais rápido?** Porque uma triagem precisa identificar casos importantes. A economia de tempo só decide depois que sabemos se o desempenho é adequado.

**O próximo passo é colocar filtros novos?** Não seria a primeira prioridade. Primeiro conferir os dados, completar as repetições e medir o desempenho com rótulos confiáveis.

**O computador com RTX 4050 foi usado?** Os arquivos publicados registram treinamento na CPU para a semente 42. A GPU pode ser usada quando o PyTorch reconhecer CUDA, mas isso ainda precisa ser registrado em novo treinamento.

## Fontes das informações apresentadas

O repositório e a relação completa de arquivos estão em `../11_fontes_e_rastreabilidade.md`. Os resultados principais vêm de `results/gondar/multiclass_v1/`; o benchmark vem de `results/gondar/architectures/exploration/`.

**Limite central:** este estudo não valida um exame médico nem três modelos diagnósticos independentes.
