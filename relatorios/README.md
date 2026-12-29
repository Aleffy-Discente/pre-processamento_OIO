# Relatórios do pré-processamento OIO+

**Registro consolidado em 9 de dezembro de 2026.** Esta pasta reúne o estado do estudo, as escolhas técnicas, os resultados observados, as limitações e o que ainda precisa ser testado. Foi preparada para quem ingressar no projeto ou precisar retomar o contexto sem depender de mensagens antigas.

## Comece por aqui

| Arquivo | Quando consultar |
| --- | --- |
| [00_resumo_executivo.md](00_resumo_executivo.md) | Saber em poucos minutos o que já foi feito e o que foi concluído. |
| [01_contexto_e_objetivos.md](01_contexto_e_objetivos.md) | Entender o OIO+, as três doenças e a restrição do hardware. |
| [02_pipeline_e_arquiteturas.md](02_pipeline_e_arquiteturas.md) | Entender como os métodos realmente funcionam e suas diferenças. |
| [03_bases_e_protocolo.md](03_bases_e_protocolo.md) | Saber o que há no Gondar, como os dados foram divididos e quais são os riscos. |
| [04_experimentos_de_imagem.md](04_experimentos_de_imagem.md) | Retomar as medições de qualidade, imagens degradadas e tempo de processamento. |
| [05_resultados_dos_modelos.md](05_resultados_dos_modelos.md) | Consultar os números de classificação, por método, classe e resolução. |
| [06_limitacoes_e_riscos.md](06_limitacoes_e_riscos.md) | Evitar conclusões clínicas indevidas e identificar problemas no experimento. |
| [07_plano_de_melhoria.md](07_plano_de_melhoria.md) | Ver quais testes devem ser feitos, em qual ordem e o que provariam. |
| [08_como_reproduzir.md](08_como_reproduzir.md) | Localizar arquivos, comandos, parâmetros e resultados. |
| [09_decisoes_e_perguntas_abertas.md](09_decisoes_e_perguntas_abertas.md) | Consultar decisões, mudanças de entendimento e pendências. |
| [10_glossario.md](10_glossario.md) | Explicações de termos usados na pesquisa. |
| [11_fontes_e_rastreabilidade.md](11_fontes_e_rastreabilidade.md) | Verificar de onde veio cada informação importante. |
| [12_parametros_e_funcionamento.md](12_parametros_e_funcionamento.md) | Consultar parâmetros atuais, funções e regras de decisão dos filtros. |
| [16_resultados_tres_sementes.md](16_resultados_tres_sementes.md) | Sementes 42, 43 e 44 na GPU; as três políticas empatam. |
| [17_recorte_disco_glaucoma.md](17_recorte_disco_glaucoma.md) | Decisão D11: recorte do disco em duas etapas. |
| [18_resultados_recorte_disco.md](18_resultados_recorte_disco.md) | recorte do disco sem ganho no Gondar; rótulos da validação do REFUGE incorretos; divisão v2. |
| [19_multibase_arquiteturas.md](19_multibase_arquiteturas.md) | COMMON × HYBRID × ALWAYS3 em sete bases públicas; HYBRID tem o melhor custo-benefício; recorte do disco não se paga. |
| [20_levantamento_bases.md](20_levantamento_bases.md) | Levantamento das sete bases; rótulos do G1020 não correspondem, 4 pares idênticos com rótulos opostos, listas de qualidade não servem para excluir automaticamente. |
| [21_glaucoma_generalizacao.md](21_glaucoma_generalizacao.md) | glaucoma sem G1020; queda em base nova depende da base, recorte do disco e aumento sem efeito em 2 das 3 bases, limiar não se transfere. |
| [22_teto_disco.md](22_teto_disco.md) | localizar o disco sem erro não melhora a AUC externa; o recorte de 2,5 DD supera a HYBRID em 2 das 3 bases, mas nenhum braço atinge 95% de sensibilidade com 50% de especificidade. |
| [23_efficientnet.md](23_efficientnet.md) | a EfficientNet-B0 supera a MobileNetV3-Small na DMRI (teste interno), tem resultado misto na retinopatia e empata no glaucoma, onde o recorte do disco ajuda nas 3 bases. |
| [24_retinopatia_aptos.md](24_retinopatia_aptos.md) | na retinopatia, a EfficientNet-B0 supera a rede atual em base nova (APTOS); mais fotos, treino com graus e 512 px não passaram no critério, e com o APTOS no treino o limiar perde mais da metade dos doentes do Messidor2. |
| [25_glaucoma_lag.md](25_glaucoma_lag.md) | **Resultado mais recente:** no LAG (base nova), o recorte do disco empata com a foto inteira; juntar os dois sobe a AUC em 0,019; o LAG no treino ajuda só no REFUGE. |
| [apresentacao/roteiro_de_fala.md](apresentacao/roteiro_de_fala.md) | Apresentar os resultados de forma informal a orientador e bolsistas. |
| [apresentacao/OIO_resultados_para_equipe.pptx](apresentacao/OIO_resultados_para_equipe.pptx) | Abrir os slides editáveis no PowerPoint. |

## Estado atual em cinco pontos

1. O projeto prepara retinografias para investigar triagem de retinopatia diabética, glaucoma e degeneração macular relacionada à idade. O equipamento-alvo informado pela equipe é **Raspberry Pi 4 Model B, 2 GB de RAM**.
2. A arquitetura mais interessante para testar é uma **etapa compartilhada seguida de três caminhos específicos**, mas ainda não está comprovado que os filtros específicos sejam necessários.
3. *(Atualizado em 15/12/2026: com três sementes na GPU, as três políticas empatam; ver 16_resultados_tres_sementes.md.)* No teste exploratório de quatro classes do Gondar, com **577 imagens e somente a semente 42 publicada**, ALWAYS3 apresentou **F1 macro de 94,54%**, COMMON 93,66% e HYBRID 93,18%.
4. A base apresenta **forte associação entre resolução e rótulo**. Por exemplo, 600 imagens de 256 × 256 são todas da classe glaucoma e 511 imagens de 300 × 300 são todas da classe DMRI. Um classificador baseado somente na resolução original atingiu 63,60% de acurácia no teste. Logo, a acurácia dos modelos não é uma medida confiável de diagnóstico clínico.
5. **Nenhuma arquitetura foi escolhida para uso clínico.** Faltam mais inicializações, controle de origem dos arquivos, dados com rótulos independentes por doença e testes de inferência no Raspberry Pi.

## Como ler as afirmações

- **Observação** significa um valor presente nos arquivos consultados ou um comportamento verificado no código.
- **Interpretação** significa uma explicação plausível, ainda sujeita a outras causas.
- **Hipótese** significa algo a testar. Não é um resultado.
- **Proposta** significa uma mudança futura. Não significa que o código já a implementa.

## Regra de manutenção

Registre novas medições em um documento novo ou acrescente uma seção datada. Não substitua números anteriores sem explicar o motivo. Para cada experimento, anote commit, configuração, conjunto de dados, semente, hardware, número de imagens e local dos arquivos brutos. Se não souber uma informação, escreva "não informado".

Este pacote é **documentação e apresentação**. Não altera o código, os modelos, o manifesto, os filtros nem os resultados existentes.
