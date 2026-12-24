# 23. A EfficientNet-B0 acerta mais que a MobileNetV3-Small em base nunca vista?

**Data:** 24/12/2026. RTX 4050 Laptop, sementes 42/43/44, `oio.bat efficientnet --exigir-gpu`, 81 treinos em 90 min, `finished_ok: true`. Código e resultados ainda sem commit (base `9032d77`). Saídas em `results/multibase/efficientnet_v1/`.

**Resposta curta:** depende da doença. No glaucoma, trocar a rede, subir a resolução ou usar fotos das outras doenças não aumentou a AUC; só o recorte do disco aumentou, nas três bases. Na retinopatia, a B0 ganhou no Messidor2 e empatou no IDRiD, o que não basta pela regra do plano. Na DMRI, a B0 ganhou, só em teste interno. Resultado exploratório: as seis bases já tinham sido vistas.

Braços: `MNV3_224` (rede atual, referência), `B0_224`, `B0_384`, `B0_384_OUTRAS` (treino com fotos das três doenças) e `B0_224_DISCO25` (recorte do disco de 2,5 diâmetros, só glaucoma). Os demais usam a HYBRID.

## AUC no teste (média das sementes)

| Doença | Base de teste | `MNV3_224` | `B0_224` | `B0_384` | `B0_384_OUTRAS` | `B0_224_DISCO25` |
|---|---|---|---|---|---|---|
| Glaucoma | ORIGA | 0,728 | 0,747 | 0,754 | 0,728 | 0,770 |
| Glaucoma | PAPILA | 0,787 | 0,759 | 0,788 | 0,783 | 0,799 |
| Glaucoma | REFUGE | 0,768 | 0,796 | 0,823 | 0,809 | 0,887 |
| Retinopatia | IDRiD | 0,916 | 0,886 | 0,884 | 0,899 | |
| Retinopatia | Messidor2 | 0,715 | 0,779 | 0,834 | 0,814 | |
| DMRI (interno) | ADAM | 0,951 | 0,970 | 0,970 | 0,964 | |

## F1 (limiar de maior F1 na validação)

Compare só dentro da mesma linha.

| Base | `MNV3_224` | `B0_224` | `B0_384` | `B0_384_OUTRAS` | `B0_224_DISCO25` |
|---|---|---|---|---|---|
| ORIGA | 0,457 | 0,511 | 0,441 | 0,503 | 0,496 |
| PAPILA | 0,493 | 0,502 | 0,440 | 0,465 | 0,458 |
| REFUGE | 0,325 | 0,476 | 0,465 | 0,395 | 0,569 |
| IDRiD | 0,854 | 0,865 | 0,862 | 0,876 | |
| Messidor2 | 0,453 | 0,521 | 0,589 | 0,557 | |
| ADAM | 0,744 | 0,828 | 0,797 | 0,833 | |

## FN e especificidade (limiar da validação, alvo de sensibilidade 0,95)

FN médio por semente / especificidade.

| Base (doentes) | `MNV3_224` | `B0_224` | `B0_384` | `B0_384_OUTRAS` | `B0_224_DISCO25` |
|---|---|---|---|---|---|
| ORIGA (168) | 4,0 / 0,07 | 1,0 / 0,04 | 3,0 / 0,10 | 10,3 / 0,14 | 5,7 / 0,25 |
| PAPILA (83) | 0,0 / 0,00 | 1,0 / 0,04 | 0,0 / 0,05 | 0,0 / 0,04 | 3,3 / 0,23 |
| REFUGE (79) | 1,0 / 0,05 | 5,3 / 0,17 | 3,0 / 0,20 | 10,3 / 0,47 | 1,7 / 0,21 |
| IDRiD (321) | 0,0 / 0,15 | 0,7 / 0,15 | 1,7 / 0,37 | 2,0 / 0,38 | |
| Messidor2 (457) | 27,0 / 0,20 | 21,7 / 0,26 | 22,7 / 0,35 | 22,0 / 0,29 | |
| ADAM (50) | 4,7 / 0,82 | 3,3 / 0,89 | 2,0 / 0,84 | 5,7 / 0,92 | |

Os FN baixos no glaucoma não são mérito: o modelo chama quase todos de doentes.

## Critério de leitura do plano P04

Efeito = diferença média de AUC maior que o maior desvio entre sementes, com o mesmo sinal nas três. A favor no glaucoma = 2 das 3 bases; na retinopatia = as 2; na DMRI = o ADAM.

| Leitura | Glaucoma | Retinopatia | DMRI |
|---|---|---|---|
| E1. rede (`B0_224` − `MNV3_224`) | não (0 de 3) | não (1 de 2) | **a favor** (+0,019) |
| E2. resolução (`B0_384` − `B0_224`) | não (0 de 3) | não (1 de 2) | não |
| E3. outras doenças (`B0_384_OUTRAS` − `B0_384`) | não | não | não (−0,006, contra) |
| E4. recorte (`B0_224_DISCO25` − `B0_224`) | **a favor** (3 de 3) | | |
| E5. candidato − `MNV3_224` | não (`B0_224`) | não (`B0_384`, 1 de 2) | **a favor** (`B0_384`, +0,019) |

- **E4, diferenças:** ORIGA +0,023 (IC95% −0,014 a 0,052), PAPILA +0,040 (−0,024 a 0,112), REFUGE +0,092 (0,032 a 0,124). No ORIGA e no PAPILA, a diferença passa o desvio por pouco e o IC95% inclui o zero.
- **E5 na DMRI:** o IC95% da diferença também inclui o zero (−0,003 a 0,040). Só nas fotos de 2124 × 2056 (47 doentes em 153), a AUC é 0,964 na `B0_384` e 0,928 na `MNV3_224`.
- **Retinopatia no Messidor2:** `B0_224` +0,064 e `B0_384` mais +0,055; no total, +0,119 sobre a rede atual (IC95% 0,101 a 0,149).

## Observações

Contas extras sobre `all_predictions.csv`, feitas depois de ver o resultado.

- **O limiar não se transfere.** No glaucoma, a especificidade na validação fica entre 0,35 e 0,46 e cai para 0,00 a 0,25 no teste (0,47 em um único caso). A sensibilidade não caiu.
- **Meta de 95% de sensibilidade com 50% de especificidade** (no ponto da curva ROC do próprio teste, só descritiva): nenhum braço atinge no glaucoma (máximo 0,40) nem no Messidor2 (0,37). Atingem no IDRiD (0,58 a 0,64) e no ADAM (0,74 a 0,86).
- **Candidato por margem pequena.** Na DMRI, a `B0_224` ficou 0,0031 abaixo da melhor validação, com desvio de 0,0029, e por isso a escolha foi a `B0_384`, mais cara. No teste, as duas empatam (0,970).
- **Treino:** nenhum dos 81 treinos teve a melhor época nas 2 últimas das 30 permitidas. Pico de 2,5 GB de memória de vídeo.

## Interpretação e hipóteses

- **Interpretação:** na retinopatia, o ganho aparece quando o treino é pequeno (Messidor2 como teste, treino só com o IDRiD, cerca de 410 fotos) e não no sentido inverso. As duas situações mudam também a câmera, então não dá para separar as causas.
- **Hipótese:** no glaucoma, o limite está no que chega à rede (região do disco) e no número de doentes, mais que na capacidade da rede.
- **Hipótese (comparação não planejada):** `B0_224_DISCO25` tem AUC média acima da `MNV3_224` nas três bases (+0,042, +0,012 e +0,119).

## Limitações

- As seis bases já foram usadas; confirmar exige base nova.
- A DMRI tem uma base só, com 50 doentes no teste.
- A mesma taxa de aprendizado foi usada nas duas redes.
- O desfoque do aumento é o mesmo em pixels a 224 e a 384 px.
- O custo no Raspberry Pi 4 não foi medido. Na CPU deste PC, só a rede levou 7 ms (`MNV3_224`), 16 ms (`B0_224`) e 33 ms (`B0_384`) por foto.

## Conclusões

1. **A rede atual não é o limite no glaucoma.** B0, 384 px e fotos das outras doenças empatam em AUC nas três bases.
2. **O recorte do disco também ajuda a B0**, nas três bases. Repete o relatório 22 em outra rede, mas nas mesmas fotos.
3. **Na DMRI, a B0 supera a MobileNetV3-Small**, em teste interno. A 384 px não acrescenta AUC sobre a 224 px.
4. **Na retinopatia, o resultado é misto:** ganho grande no Messidor2 e empate no IDRiD.
5. **Juntar as doenças no treino não ajudou** em nenhuma.
6. **O limiar continua sem se transferir** em glaucoma e retinopatia, mesmo quando a AUC sobe.

## Próximos passos

- Humano: decidir a D19 (rede por doença) e a atualização da D14 (relatório 09).
- Trazer bases novas, sobretudo de glaucoma (AIROGS ou LAG), para confirmar o recorte e a B0.
- Medir `B0_224`, `B0_384` e o recorte no Raspberry Pi 4 antes de qualquer adoção.
- Estudar o ajuste do limiar no equipamento de destino.
