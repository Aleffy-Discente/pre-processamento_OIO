# 24. O que recupera os doentes de grau 2 na retinopatia: mais fotos, graus ou 512 px?

**Data:** 24/12/2026. RTX 4050 Laptop, sementes 42/43/44, `oio.bat retinopatia_aptos --exigir-gpu`, 42 treinos em 153 min, `finished_ok: true`. Código e resultados ainda sem commit (base `3689367`). Saídas em `results/multibase/retinopatia_aptos_v1/`; auditoria da base em `results/multibase/auditoria_aptos_v1/`.

**Resposta curta:** nenhuma das três mudanças passou no critério do plano. A troca da rede passou: a EfficientNet-B0 supera a MobileNetV3-Small no APTOS, base nunca usada. **Alerta:** com o APTOS no treino, o limiar da validação deixa passar mais da metade dos doentes do Messidor2.

"Doente" é grau 2 ou mais. Braços: `MNV3_224` (rede atual), `B0_384`, `B0_384_GRAUS` (treino com os graus em ordem) e `B0_512`. Nos testes no IDRiD e no Messidor2, eles treinam com a outra base e o APTOS; `B0_384_SEM_APTOS` treina só com a outra base. No teste no APTOS, todos treinam com IDRiD e Messidor2. Tudo com a HYBRID.

## AUC no teste (média das sementes ± desvio)

| Teste | `MNV3_224` | `B0_384_SEM_APTOS` | `B0_384` | `B0_384_GRAUS` | `B0_512` |
|---|---|---|---|---|---|
| APTOS* | 0,857 ± 0,004 | | 0,888 ± 0,007 | 0,871 ± 0,023 | 0,904 ± 0,007 |
| IDRiD | 0,941 ± 0,006 | 0,884 ± 0,043 | 0,967 ± 0,001 | 0,952 ± 0,003 | 0,961 ± 0,006 |
| Messidor2 | 0,733 ± 0,013 | 0,834 ± 0,014 | 0,846 ± 0,019 | 0,861 ± 0,018 | 0,864 ± 0,010 |

*Só as fotos de 2416 × 1736 e 2588 × 1958 (1.160), porque nas demais o tamanho quase entrega o rótulo.

## FN e especificidade (limiar da validação, alvo de sensibilidade 0,95)

FN médio por semente / especificidade.

| Teste (doentes) | `MNV3_224` | `B0_384_SEM_APTOS` | `B0_384` | `B0_384_GRAUS` | `B0_512` |
|---|---|---|---|---|---|
| APTOS* (625) | 7,0 / 0,34 | | 1,0 / 0,43 | 0,7 / 0,45 | 1,3 / 0,43 |
| IDRiD (321) | 16,7 / 0,62 | 1,7 / 0,37 | 29,3 / 0,90 | 14,7 / 0,69 | 20,0 / 0,81 |
| Messidor2 (457) | **313,0** / 0,95 | 22,7 / 0,35 | **247,7** / 0,97 | **278,3** / 0,98 | **237,0** / 0,96 |

## Grau 2

AUC do grau 2 contra o grau 0 / FN médio só do grau 2.

| Teste (fotos de grau 2) | `MNV3_224` | `B0_384_SEM_APTOS` | `B0_384` | `B0_384_GRAUS` | `B0_512` |
|---|---|---|---|---|---|
| APTOS* (393) | 0,972 / 4,7 | | 0,997 / 1,0 | 0,998 / 0,3 | 0,998 / 1,0 |
| IDRiD (167) | 0,900 / 16,3 | 0,874 / 1,7 | 0,942 / 26,7 | 0,916 / 14,3 | 0,936 / 19,7 |
| Messidor2 (347) | 0,671 / 285,7 | 0,799 / 22,0 | 0,801 / 237,0 | 0,819 / 268,7 | 0,830 / 226,0 |

F1 (limiar de maior F1 na validação), na ordem das colunas: APTOS 0,802 / – / 0,821 / 0,832 / 0,823; IDRiD 0,891 / 0,862 / 0,918 / 0,898 / 0,911; Messidor2 0,413 / 0,589 / 0,554 / 0,523 / 0,599.

## Critério de leitura do plano P06

Efeito = diferença média de AUC maior que o maior desvio entre sementes, com o mesmo sinal nas três.

| Leitura | APTOS | IDRiD | Messidor2 | Resposta |
|---|---|---|---|---|
| R1. com × sem APTOS | | +0,083, efeito | +0,012, empate | **não**: exigia efeito no Messidor2 |
| R2. graus × duas classes | −0,017, empate | −0,015, efeito contra | +0,015, empate | **não** (0 de 3) |
| R3. 512 × 384 px | +0,016, efeito | −0,005, empate | +0,018, empate | **não** (1 de 3) |
| R4. `B0_384` × `MNV3_224` | +0,031, efeito (IC95% 0,011 a 0,049) | +0,026, efeito | +0,113, efeito | **a favor** (decidida só no APTOS) |

- **R3 ficou no limite:** no Messidor2, as três sementes favorecem 512 px, mas a diferença (0,018) não passa do desvio (0,019).
- **Só o APTOS confirma.** IDRiD e Messidor2 já tinham sido usados.

## O limiar com o APTOS no treino

**Observação.** No Messidor2, a sensibilidade cai de 0,95 na validação para 0,46 no teste (`B0_384`) e 0,32 (`MNV3_224`). Sem o APTOS, fica em 0,95, com especificidade de 0,35. A AUC quase não muda: o problema é a posição do limiar.

**Contas extras** sobre `all_predictions.csv`, feitas depois de ver o teste:

- A nota mediana dos doentes do Messidor2 cai de 0,72 sem o APTOS para 0,26 com ele (`B0_384`).
- O APTOS é 88% da validação nesse teste. Tirar o limiar só do IDRiD não resolve: a sensibilidade vai a 0,51.
- Com 95% de sensibilidade no próprio Messidor2 (só descritivo), a especificidade é 0,31 com o APTOS e 0,37 sem ele. Nenhum braço chega a 0,50. No APTOS* (0,53 a 0,68) e no IDRiD (0,61 a 0,78), todos chegam.

## O que a AUC do APTOS mede

**Observação** (contas extras, `B0_384`): a rede separa os graus 2 a 4 do grau 0 com AUC de 0,998, mas do grau 1 com só 0,783. Dos 305 falsos positivos por semente, 268 são de grau 1.

- **O filtro de tamanho não elimina a confusão.** Dos 262 saudáveis de grau 0 usados, 231 são de 2588 × 1958; das 273 fotos de grau 1 usadas, 229 são de 2416 × 1736.
- **Dentro de cada tamanho, a vantagem da B0 é menor:** +0,011 em 2416 × 1736 (empate) e +0,010 em 2588 × 1958 (efeito).
- **Hipótese:** parte da separação vem da origem das fotos, não das lesões. O grau 1 é separado do grau 0 com AUC de 0,984 no APTOS*, contra 0,618 no IDRiD e 0,512 no Messidor2.

## Interpretação

- O APTOS ajuda muito no IDRiD, mas não no Messidor2. "Faltavam fotos" não explica tudo; a semelhança entre as bases pode pesar. O estudo não separa as duas causas nem prova o atalho do tamanho.
- A vantagem da B0 depende do treino: no IDRiD, ela empatava sem o APTOS (relatório 23) e ganha com ele.

## Limitações

- O APTOS não informa o paciente: os dois olhos podem cair em treino e validação.
- 13 fotos do APTOS saíram por terem cópia exata com rótulo oposto; 49 ficaram fora da perda de graus.
- O IC95% usa a nota média das três sementes e por isso não fica centrado na diferença média de AUC.
- O custo da B0 no Raspberry Pi 4 não foi medido.

## Conclusões

1. **Nenhuma das três mudanças recupera o grau 2 de forma consistente.** No Messidor2, a AUC do grau 2 fica entre 0,80 e 0,83 em todos os braços com B0.
2. **A EfficientNet-B0 a 384 px supera a rede atual em base nova**, com efeito também no IDRiD e no Messidor2. No APTOS, parte da vantagem pode vir da mistura de tamanhos.
3. **Misturar o APTOS não passou no critério** e, no Messidor2, levou os FN de 22,7 para 247,7 por semente.
4. **Treinar com graus não ajudou**, e piorou a AUC no IDRiD.
5. **512 px é sugestivo, mas insuficiente:** efeito em 1 de 3 bases.
6. **Uma AUC alta não garante triagem segura:** o limiar da validação não se transfere para o Messidor2.

## Próximos passos

- Humano: decidir a D19 (rede na retinopatia) e a D20 (APTOS no treino) no relatório 09.
- Medir `B0_384` no Raspberry Pi 4 antes de qualquer adoção.
- Estudar a transferência do limiar com fotos do equipamento real, ainda sem garantia de obtê-las.
- Investigar por que o grau 1 do APTOS se separa tão bem do grau 0 antes de usar a base de novo como teste.
