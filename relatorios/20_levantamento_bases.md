# 20. As sete bases têm imagens defeituosas ou rótulos contraditórios?

**Data:** 23/12/2026. RTX 4050 Laptop, sem sementes (levantamento, sem treino), `notebooks/09_levantamento_bases.ipynb` (7 min) e `oio.bat auditar_rotulos` (98 s), commit `1a117cd`, `finished_ok: true`. Saídas em `results/multibase/levantamento_bases_v1/` e `results/multibase/auditoria_rotulos_v1/`.

**Resposta curta:** os arquivos abrem sem erro, mas o G1020 tem rótulos que não se sustentam e há 4 pares de arquivos idênticos com rótulos opostos (ADAM e IDRiD). A contagem de "quase duplicatas" do levantamento **não serve**. A revisão visual abaixo é preliminar: os vereditos humanos ainda não foram preenchidos.

## Integridade e rótulos

Pares do mesmo olho: alinhamento de pontos, corte 30. "Cópia exata": mesmo SHA-256.

| Base | Imagens | Ausentes | Pares do mesmo olho (opostos) | Veredito | Cópias exatas na base (opostas) |
|---|---:|---:|---:|---|---:|
| ADAM | 1.200 | 52 | 35 (2) | inconclusivo | 10 (2) |
| G1020 | 1.020 | 0 | 67 (22) | **rótulo não corresponde** | 0 |
| IDRiD | 516 | 0 | 9 (2) | inconclusivo | 6 (2) |
| Messidor2 | 1.748 | 0 | 33 (6) | inconclusivo | 0 |
| ORIGA | 650 | 0 | 8 (1) | inconclusivo | 0 |
| PAPILA | 488 | 0 | 0 | sem pares suficientes | 0 |
| REFUGE | 1.200 | 0 | 22 (0) | inconclusivo | 0 |

A linha do REFUGE não inclui a validação oficial (26 pares, 0 opostos).

- **Observação:** nenhuma imagem ilegível, truncada ou com extensão errada; nenhuma contradição interna nos `labels.csv`. As 52 ausentes do ADAM são da validação.
- **Observação:** os 4 pares exatos opostos são `ADAM_N0011`/`V0146`, `ADAM_N0012`/`V0375`, `IDRiD_train_021`/`391` e `IDRiD_train_118`/`test_064`. Em cada par, pelo menos um rótulo está errado. A regra do veredito dá "inconclusivo" para essas bases, mas esses casos são certos.
- **Observação:** há 7 cópias exatas entre ADAM e REFUGE. As tarefas são diferentes (DMRI e glaucoma), então não há contradição nem vazamento nos estudos atuais.
- **Observação:** nos pares opostos do G1020 mostrados na folha (12 de 22), a árvore vascular coincide. Isso não substitui a conferência humana prevista no P01.
- **Observação:** no Messidor2, os 33 pares têm `patient_id` diferentes; os 6 opostos parecem o mesmo olho na folha. **Interpretação:** separar por `patient_id` não separa esses olhos.
- Ausência de contradição não prova rótulo certo: a validação do REFUGE (relatório 18) sai com 0 opostos em 26 pares.

## Quase duplicatas: alarme falso

**Observação:** dentro das bases, o pHash/dHash marcou 884 pares não idênticos; o alinhamento de pontos confirma 12. Uma amostra de 8 pares não confirmados (ADAM, REFUGE, Messidor2 e IDRiD) era de fotos diferentes. **Interpretação:** o campo redondo sobre fundo preto domina o hash. As colunas `pares_duplicados` e `duplicados_rotulo_oposto` de `resumo_bases.csv` não devem ser usadas. Os 384 pares não idênticos entre ADAM e REFUGE não foram conferidos.

## Qualidade: o que as listas apontam

Revisão preliminar em miniaturas de 320 px, 24 das 49 folhas.

| Lista | O que se viu | Serve para excluir? |
|---|---|---|
| muito escura (21 imagens; 17 no PAPILA) | escuras de fato | candidata, após revisão |
| reflexo, G1020 | maioria com clarão de flash | candidata, após revisão |
| reflexo, REFUGE | marca o disco óptico claro | **não** |
| borrada, IDRiD, Messidor2 e REFUGE | maioria com vasos visíveis; entram lesões claras e brilho na borda | **não** |
| borrada, ADAM, G1020, ORIGA e PAPILA | mistura de defeito real, lesão e sombra | indefinido |

- **Observação:** as métricas separam bem a degradação artificial (AUC ≥ 0,98 no nível 3). **Interpretação:** isso não basta, porque nas fotos reais lesões e disco também mudam o valor.
- **Observação:** no REFUGE, 30% das imagens de glaucoma e 8% das demais caem em alguma lista; na lista de reflexo, 10 de 24 são glaucoma (a base tem 10%). Excluir por essas listas removeria doentes. PAPILA (28% × 17%) e ORIGA (26% × 17%) vão no mesmo sentido.

## Resolução ligada ao rótulo no ADAM

**Observação:** há DMRI em 30,7% das imagens 2124 × 2056 e em 3,6% das 1444 × 1444. No teste do relatório 19, só a resolução dá AUC 0,685.

| AUC no teste do ADAM, média de 3 sementes | COMMON | HYBRID | ALWAYS3 |
|---|---:|---:|---:|
| Todas (229 imagens, 51 doentes) | 0,927 | 0,925 | 0,926 |
| Só 2124 × 2056 (154 imagens, 49 doentes) | 0,903 | 0,900 | 0,899 |
| Sem a cópia exata de treino ou validação (228) | 0,927 | 0,924 | 0,925 |

**Interpretação:** a resolução e a cópia vazada explicam pouco; o número do relatório 19 se mantém em essência, e as três políticas continuam empatadas. As 1444 × 1444 têm só 2 doentes no teste, então a AUC delas não informa.

## Conclusões

1. **G1020 deve sair dos estudos de glaucoma** (critério do plano). Isso já está previsto no P01 como D13 e ainda não foi registrado no relatório 09. A coluna do G1020 no relatório 19 não mede o modelo.
2. **Há 4 pares com erro certo de rótulo** no ADAM e no IDRiD (proposta D15).
3. **Nenhuma lista de qualidade deve excluir imagem automaticamente** (proposta D16). "Borrada" e "reflexo" erram em pelo menos uma base e tendem a atingir imagens com achados.
4. **O levantamento não achou problema que mude a leitura do relatório 19 na DMRI.**
5. Falta recuperar ou declarar as 52 imagens ausentes do ADAM.

## Próximos passos

- Humano: preencher `data/processed/levantamento_bases/revisao.csv`, começando por muito escura, reflexo e borrada.
- Executar o P01 (retira o G1020).
- Decidir D15 e D16.
- Corrigir o critério de quase duplicata (confirmar o hash com alinhamento de pontos) antes de usá-lo em base nova.
- Conferir nos próximos estudos com ADAM a AUC por resolução.
