# Registro de decisões e perguntas abertas

Este é um registro **datado**. Diferencia opções já adotadas no código de sugestões ainda não implementadas. O intuito é permitir que futuros bolsistas entendam *por que* uma decisão foi tomada e o que poderia fazê-la mudar.

## D01. Compartilhar operações comuns

- **Estado:** mantido como escolha de engenharia.
- **Motivo:** executar uma preparação idêntica uma vez evita repetição sem acrescentar informação.
- **Evidência:** no benchmark de 18 medições por método, ALWAYS3 teve mediana de 89,18 ms e ALWAYS3_REDUNDANT de 195,51 ms.
- **Ressalva:** a economia foi medida em PC Windows, não em Raspberry Pi 4.

## D02. Não assumir que simplicidade significa qualidade de diagnóstico

- **Estado:** revisão de recomendação anterior.
- **Motivo:** SSIM, MAE e tempo de execução medem coisas diferentes de reconhecer lesões. O método comum pode ser mais barato e ainda perder casos; o específico pode realçar informação útil ou criar artefatos.
- **Consequência:** COMMON, HYBRID e ALWAYS3 permanecem candidatos. Não impor filtro único como resultado antes da avaliação diagnóstica.

## D03. Não preencher diagnósticos independentes com nomes de pasta

- **Estado:** regra mantida.
- **Motivo:** as quatro pastas do Gondar não informam ausência das outras doenças nem identificador de paciente.
- **Consequência:** manter `diagnostic_manifest.csv` sem rótulos clínicos inventados e usar estudo multiclasse **apenas como exploração**.

## D04. Interpretar ALWAYS3 como melhor candidato exploratório, não como vencedor final

- **Estado:** interpretação após semente 42.
- **Evidência:** F1 macro de 94,54% no teste, versus 93,66% COMMON e 93,18% HYBRID.
- **Limite:** F1 com diferença de 1,37 ponto percentual para HYBRID e intervalo de confiança de -0,12 a +2,82 pontos percentuais; somente uma semente; confundimento por resolução.
- **Condição para revisão:** repetir treinamentos, avaliar subconjuntos comparáveis e bases independentes.

## D05. Tratar o viés de resolução como bloqueador de conclusão clínica

- **Estado:** atenção prioritária.
- **Evidência:** resolução 256 × 256 ocorre apenas em glaucoma e 300 × 300 apenas em DMRI nos metadados; uma referência que consulta somente resolução original acerta 63,60% das 577 imagens de teste.
- **Consequência:** não anunciar percentuais altos como qualidade clínica.

## D06. Priorizar desenho experimental antes de novos filtros

- **Estado:** proposta, ainda sem implementação completa.
- **Motivo:** testar mais técnicas na mesma base confundida pode aumentar acertos sem aumentar capacidade clínica.
- **Ação proposta:** investigar agrupamento por paciente, origem e resolução, medir efeito isolado dos filtros e validar externamente.

## D07. Não alterar o código do estudo de quatro pastas antes das sementes 43 e 44

- **Data:** 15/12/2026.
- **Decisão:** as novas ferramentas ficam em módulos separados. Os cinco arquivos que formam a impressão digital do estudo não mudam, para que 43 e 44 usem o mesmo código da 42.
- **Detalhes:** `docs/SOLUCOES_PLANO_MELHORIA.md`.

## D08. Medir o vazamento por quase-duplicatas sem refazer o split

- **Data:** 15/12/2026.
- **Evidência:** 17 de 577 imagens de teste (glaucoma) têm cópia forte no treino. Sem elas, o F1 macro cai cerca de 0,2 a 0,3 ponto percentual e a ordem dos métodos não muda.
- **Decisão:** manter o split atual e relatar também o "teste limpo". Um split v2 deve manter cada grupo de quase-duplicatas na mesma partição.

## D09. O alerta de desfoque está confundido com a resolução

- **Data:** 15/12/2026.
- **Evidência:** em 48 imagens de validação, `blur` marcou 100% das imagens de DMRI (300 × 300, ampliadas) e 0% das normais. A regra adaptativa aplicou o CLAHE de RD e de glaucoma em só 6% das imagens.
- **Proposta:** corrigir o cálculo do desfoque em um estudo v2, com retreino de todas as políticas. Não corrigir no estudo atual.

## D10. Revisar D04: ALWAYS3 deixa de ser o candidato preferido

- **Data:** 15/12/2026.
- **Evidência:** com as sementes 42, 43 e 44 na GPU, o F1 macro médio foi HYBRID 93,34%, COMMON 92,86% e ALWAYS3 92,64%. Nenhuma diferença pareada mantém o sinal nas três sementes, e nenhum IC95 exclui o zero. A semente 42 na CPU (94,54% para ALWAYS3) não se repetiu na GPU (93,25%).
- **Decisão:** tratar as três políticas como empatadas no Gondar. Usar COMMON como referência, pelo menor custo, até haver evidência contrária. Detalhes em `16_resultados_tres_sementes.md`.

## D11. Priorizar o recorte do disco e medir pela sensibilidade

- **Registro completo:** `17_recorte_disco_glaucoma.md`, com evidência, decisão e critério de adoção. Os resultados estão em `18_resultados_recorte_disco.md`.

## D12. HYBRID como arquitetura base

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano ao aprovar o plano P01. Revisa D10.
- **Evidência:** `19_multibase_arquiteturas.md`: nas bases públicas, COMMON, HYBRID e ALWAYS3 empatam em acerto na DMRI e no glaucoma; a HYBRID tem o menor custo (49 ms por imagem no glaucoma, contra 144 ms da HYBRID_DISCO).
- **Decisão:** usar a HYBRID como ponto de partida dos estudos novos. O recorte do disco e o aumento de dados são avaliados sobre ela (P01, futura D14).
- **Condição para revisão:** outra política com efeito favorável em pelo menos 2 das 3 bases externas de glaucoma, com as três sementes.
- **Atualização de 23/12/2026 (proposta, aguardando decisão):** o recorte de 2,5 DD com o detector atual (`AUTO_25`) atende à condição: efeito sobre a HYBRID no ORIGA (+0,052) e no REFUGE (+0,091), empate no PAPILA (`22_teto_disco.md`). A comparação foi feita depois de ver o resultado, em bases já usadas. Opções:
  - **(a)** manter a HYBRID como base e levar o `AUTO_25` como candidato a uma base nova: evita decidir com dados já vistos, mas adia a mudança. **Recomendada pelo agente.**
  - **(b)** trocar já a base do glaucoma pelo `AUTO_25`: aproveita o ganho de AUC, mas o custo não foi medido e o FN é alto no PAPILA (24,3 de 83).
- **Decisão de 24/12/2026 (humano):** opção (a). A HYBRID continua como base e o `AUTO_25` é candidato a ser testado em base nova.

## D13. G1020 fora dos estudos de glaucoma

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano ao aprovar o plano P01.
- **Evidência:** `20_levantamento_bases.md`: em 67 pares do mesmo olho, 22 têm rótulos opostos; o veredito é "rótulo não corresponde".
- **Decisão:** não usar o G1020 em treino, validação nem teste de glaucoma.
- **Condição para revisão:** cópia da base que passe em `oio.bat auditar_rotulos`.

## D14. Recorte do disco e aumento de dados com a HYBRID

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano em 24/12/2026.
- **Evidência:** `21_glaucoma_generalizacao.md`: em base externa, `HYBRID_DISCO` só teve efeito sobre a HYBRID no ORIGA; o aumento só no PAPILA. O `DISCO_25` superou o `ALWAYS3_DISCO` no REFUGE (+0,069) e empatou nas outras.
- **Proposta:** manter a HYBRID sem recorte. Para o aumento, há duas opções: mantê-lo nos estudos novos (cobre foto escura e desfocada, sem prejuízo medido de AUC) ou retirá-lo (mais simples, sem ganho consistente).
- **Condição para revisão:** revisão dos recortes (C9) concluída, ou `DISCO_25` confirmado em base nunca usada.
- **Atualização de 23/12/2026 (proposta, aguardando decisão):** C9 foi concluída e o P03 testou o disco localizado sem erro (`22_teto_disco.md`). O recorte de 2,5 DD superou a HYBRID em 2 das 3 bases; o de 4 DD com o detector atual empatou nas três. Proposta: abandonar o `HYBRID_DISCO` de 4 DD, manter só o de 2,5 DD como candidato e não construir detector novo agora. O P03 não testou o aumento de dados: as duas opções acima continuam abertas.
- **Atualização de 24/12/2026 (evidência nova, sem mudar a proposta):** com a EfficientNet-B0, o recorte de 2,5 DD teve efeito sobre a HYBRID nas 3 bases (+0,023, +0,040 e +0,092; `23_efficientnet.md`). São as mesmas bases já usadas, e o IC95% inclui o zero no ORIGA e no PAPILA. Vale também para a revisão de D12.
- **Decisão de 24/12/2026 (humano):** abandonar o `HYBRID_DISCO` de 4 DD, manter só o recorte de 2,5 DD como candidato e manter o aumento de dados nos estudos novos. A HYBRID segue sem recorte como base (D12).

## D15. Retirar os pares idênticos com rótulos opostos (ADAM e IDRiD)

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano.
- **Evidência:** 4 pares de arquivos com o mesmo SHA-256 e rótulos opostos (`20_levantamento_bases.md`).
- **Proposta:** nos estudos novos, excluir as duas imagens de cada par, sem escolher um dos rótulos. Alternativa: conferir com a fonte original da base qual rótulo vale (recupera 4 imagens, exige acesso à fonte).
- **Condição para revisão:** cópia da base obtida da fonte original sem a contradição.

## D16. Listas de qualidade não excluem imagem sem revisão humana

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano em 24/12/2026.
- **Evidência:** na revisão preliminar, "borrada" e "reflexo" marcam lesões ou o disco óptico; no REFUGE, 30% das imagens de glaucoma e 8% das demais caem em alguma lista (`20_levantamento_bases.md`). Relacionada a D09.
- **Proposta:** nenhuma exclusão automática por métrica de qualidade; só por veredito em `revisao.csv`. Não usar a contagem de quase duplicatas por pHash/dHash sem confirmação por alinhamento de pontos.
- **Condição para revisão:** vereditos humanos preenchidos ou métrica nova validada em fotos reais.
- **Decisão de 24/12/2026 (humano):** proposta aceita. Métrica de qualidade não exclui foto sem revisão humana; a exceção para foto muito escura da D17 continua valendo.

## D17. Descarte de fotos ruins nos estudos de glaucoma

- **Data:** 23/12/2026.
- **Estado:** decidido pelo humano ao aprovar o plano P01. É uma exceção à proposta D16, só para "muito escura".
- **Evidência:** `20_levantamento_bases.md`: a lista "muito escura" acerta (fotos escuras de fato); "borrada" erra e precisa de revisão humana. Em REFUGE, ORIGA e PAPILA, 17 imagens utilizáveis têm brilho mediano abaixo de 30.
- **Decisão:** descartar de treino, validação e teste as muito escuras (automático, brilho mediano < 30) e as borradas com veredito humano `ruim`. Todo resultado informa quantas fotos e quantos doentes foram descartados.
- **Limitação:** o resultado vale para um equipamento que recusa foto ruim, e não se compara direto com o relatório 19.
- **Condição para revisão:** evidência de que o descarte retira doentes em excesso ou piora o resultado em base nova.
- **Atualização de 23/12/2026 (proposta, aguardando decisão):** no P03, a pessoa que marcou os discos excluiu mais uma foto por qualidade (`ORIGA_531`, sem glaucoma), fora das duas regras acima. Proposta: registrar a exclusão como válida só para o P03.
- **Decisão de 24/12/2026 (humano):** a exclusão da `ORIGA_531` vale só para o P03.

## D18. Foto sem disco localizável no equipamento real

- **Data:** 23/12/2026.
- **Estado:** proposta, aguardando decisão. Só importa se o recorte do disco for adotado (D12 e D14).
- **Evidência:** `22_teto_disco.md`: o detector erra 17,4% no ORIGA, 10,6% no PAPILA e 3,1% no REFUGE. A trava por confiança não separa bem: com corte 3,5, barra 9 dos 113 erros do ORIGA e aceita 43% das fotos com o disco coberto; no PAPILA, recusa 27% das fotos corretas.
- **Opções:**
  - **(a)** pedir nova foto: mais seguro, mas barra fotos boas e, no ORIGA, deixa passar quase todos os erros;
  - **(b)** usar a retina inteira: sempre responde, mas a rede precisa ter sido treinada também com ela, e a trava tem de reconhecer o erro;
  - **(c)** recortar e avisar: mais simples, com risco de falso negativo.
- **Proposta:** não fixar corte de confiança agora. As opções (a) e (b) dependem de uma trava que reconheça o erro, e a atual não reconhece no ORIGA.
- **Condição para revisão:** adoção do recorte ou uma trava nova validada em mais de uma base.

## D19. Rede de classificação por doença

- **Data:** 24/12/2026.
- **Estado:** decidido pelo humano em 24/12/2026.
- **Evidência:** `23_efficientnet.md`: a EfficientNet-B0 supera a MobileNetV3-Small na DMRI (ADAM, teste interno, +0,019; IC95% inclui o zero), ganha só em 1 de 2 bases na retinopatia e empata nas 3 de glaucoma.
- **Opções para a DMRI:**
  - **(a)** levar a B0 a 224 px para medir no Raspberry Pi 4: empata em AUC com a de 384 px e custa menos. **Recomendada pelo agente.** Não é o candidato pela regra do P04, que escolheu a de 384 px por 0,0003 na validação;
  - **(b)** levar a `B0_384`, como manda a regra do plano: segue o critério registrado, com cerca do dobro do tempo da rede neste PC;
  - **(c)** manter a MobileNetV3-Small até haver uma segunda base de DMRI: mais barato e evita decidir com teste interno.
- **Proposta para glaucoma e retinopatia:** manter a MobileNetV3-Small. Na retinopatia, repetir a comparação com uma base nova, por causa do ganho no Messidor2.
- **Condição para revisão:** base nova testada ou custo medido no Raspberry Pi 4.
- **Atualização de 24/12/2026 (proposta, aguardando decisão):** a retinopatia foi repetida com uma base nova (`24_retinopatia_aptos.md`). No APTOS, a `B0_384` supera a MobileNetV3-Small em 0,031 de AUC (IC95% 0,011 a 0,049), com efeito também no IDRiD e no Messidor2. Dentro de cada tamanho de foto do APTOS, a vantagem cai para cerca de 0,01. Opções para a retinopatia:
  - **(a)** adotar a `B0_384` como rede dos próximos estudos e medi-la no Raspberry Pi 4 antes de levá-la ao equipamento: segue o critério do P06. **Recomendada pelo agente.**
  - **(b)** manter a MobileNetV3-Small até medir o custo: mais barato, mas mantém a rede com menor AUC nas três bases.
  - A proposta para o glaucoma não muda. Nenhuma das opções resolve a transferência do limiar.
- **Decisão de 24/12/2026 (humano):** usar a EfficientNet-B0 a 224 px nas três doenças.
- **Limitações da decisão:** a evidência não é igual nas três.
  - DMRI: a `B0_224` supera a MobileNetV3-Small em teste interno (`23_efficientnet.md`).
  - Glaucoma: as duas empatam nas três bases (`23_efficientnet.md`).
  - Retinopatia: resultado misto. Sem o APTOS, a `B0_224` fica acima no Messidor2 (0,779 × 0,715) e abaixo no IDRiD (0,886 × 0,916). A `B0_384` teve 0,834 no Messidor2 e 0,884 no IDRiD. O ganho medido no `24_retinopatia_aptos.md` é da `B0_384`; a 224 px não foi testada lá.
  - O custo no Raspberry Pi 4 ainda não foi medido.

## D20. APTOS no treino da retinopatia

- **Data:** 24/12/2026.
- **Estado:** decidido pelo humano em 24/12/2026.
- **Evidência:** `24_retinopatia_aptos.md`: com o APTOS no treino, a AUC da `B0_384` sobe 0,083 no IDRiD e empata no Messidor2 (+0,012). No Messidor2, os FN com o limiar da validação passam de 22,7 para 247,7 por semente (de 457 doentes).
- **Opções:**
  - **(a)** não misturar o APTOS por enquanto: segue o critério do P06 e evita o aumento de FN, mas abre mão do ganho no IDRiD. **Recomendada pelo agente.**
  - **(b)** misturar com peso ou amostragem que limite a parte do APTOS: pode manter o ganho, mas exige estudo novo, sem garantia de corrigir o limiar;
  - **(c)** misturar como no P06: maior AUC no IDRiD, com risco alto de falso negativo em câmera nova.
- **Condição para revisão:** forma de ajustar o limiar validada em base externa, ou outra base (por exemplo, DDR) que mostre ganho no Messidor2.
- **Decisão de 24/12/2026 (humano):** opção (a), não misturar o APTOS no treino.

## D21. Entradas do glaucoma depois do teste no LAG

- **Data:** 28/12/2026.
- **Estado:** proposta, aguardando decisão.
- **Evidência:** `25_glaucoma_lag.md`: no LAG, o recorte de 2,5 DD empata com a foto inteira em AUC (0,885 × 0,885); a média das duas notas chega a 0,904 (+0,019 sobre o recorte, IC95% 0,013 a 0,019). O LAG no treino teve efeito a favor só no REFUGE e piorou o PAPILA com o recorte. Afeta D12, D14 e D18.
- **Opções:**
  - **(a)** manter a HYBRID sem recorte como base (D12) e levar `DUAS` ao Raspberry Pi 4 como candidato: segue o plano P05 e não adota custo sem medir. **Recomendada pelo agente.**
  - **(b)** adotar `DUAS` já: maior AUC no LAG, mas custo não medido, depende da D18 e não ganhou no REFUGE.
  - **(c)** descartar o recorte: mais simples e barato, mas abre mão do ganho de `DUAS`.
- **LAG no treino (proposta):** não adotar como padrão, porque o efeito muda de sinal entre as bases.
- **Condição para revisão:** custo medido no Raspberry Pi 4 ou outra base nova.

## Perguntas para a próxima reunião com o orientador

1. A equipe consegue obter rótulos de presença e ausência para cada doença, com autorização adequada?
2. Existem IDs de paciente, olho, data de captura ou origem do dispositivo nos datasets disponíveis?
3. Podemos montar um conjunto externo que não compartilhe a origem das fotos com o treinamento?
4. A equipe concorda em preservar o teste atual como exploratório e usar outro conjunto para confirmar mudanças?
5. Qual será a regra de decisão no equipamento real quando a captura estiver desfocada ou saturada? Solicitar outra foto, suspender uma análise ou gerar um alerta?
6. Quando será possível medir o fluxo completo no Raspberry Pi 4 de 2 GB?

## Modelo para registrar decisões novas

```markdown
### Dnn. Nome da decisão
- Data:
- Proposta:
- Alternativas consideradas:
- Evidência ou fonte:
- Decisão:
- Limitações:
- Próximo ponto de verificação:
```
