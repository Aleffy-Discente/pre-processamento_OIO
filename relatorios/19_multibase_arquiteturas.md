# 19. COMMON × HYBRID × ALWAYS3 em sete bases públicas, com base externa

**Data:** 16/12/2026. GPU local, sementes 42/43/44, `oio.bat multibase --exigir-gpu`. Saídas em `results/multibase/v1/`. Cada base é o teste uma vez (treino e validação nas outras); limiar escolhido na validação para sensibilidade 0,95.

## Custo (pré-processamento das três vistas, CPU, mediana por imagem)

| Arquitetura | glaucoma | rdr | amd |
|---|---:|---:|---:|
| COMMON | 51 ms (1,00) | 76 ms (1,00) | 49 ms (1,00) |
| HYBRID | 49 ms (0,95) | 61 ms (0,80) | 48 ms (0,96) |
| ALWAYS3 | 70 ms (1,37) | 92 ms (1,21) | 83 ms (1,69) |
| COMMON_DISCO | 141 ms (2,76) | | |
| HYBRID_DISCO | 144 ms (2,82) | | |
| ALWAYS3_DISCO | 242 ms (4,74) | | |

O HYBRID é o mais barato: só aplica o filtro quando a imagem pede. O recorte do disco custa 90 a 170 ms a mais por imagem.

## Acerto no teste externo (AUC média de 3 sementes; FN = doentes chamados de normal, média por semente)

| Tarefa / base de teste | COMMON | HYBRID | ALWAYS3 | melhor _DISCO |
|---|---|---|---|---|
| DMRI, ADAM (interna, 51 doentes) | 0,927 / 1,0 FN | 0,925 / 1,3 | 0,926 / 1,3 | – |
| RDR, teste IDRiD (323) | 0,890 / 7,7 | 0,881 / 1,3 | 0,894 / 1,3 | – |
| RDR, teste Messidor2 (457) | 0,660 / 205 | **0,696** / 165 | 0,662 / **138** | – |
| Glaucoma, teste REFUGE (80) | 0,783 / 5,0 | 0,764 / 6,7 | 0,785 / 7,7 | 0,777 / 7,0 (COMMON_DISCO) |
| Glaucoma, teste ORIGA (168) | 0,711 / 1,7 | 0,732 / 1,3 | 0,744 / 1,7 | 0,723 / 5,0 (ALWAYS3_DISCO) |
| Glaucoma, teste PAPILA (87) | 0,622 / 0 | 0,665 / 0 | 0,617 / 0 | **0,781** / 0,7 (ALWAYS3_DISCO) |
| Glaucoma, teste G1020 (296) | 0,500 / 16 | 0,506 / 20 | 0,497 / 15 | 0,492 / 12 |

## Conclusões

1. **As três arquiteturas empatam em acerto** na DMRI e no glaucoma: as diferenças de AUC (0,01 a 0,04) estão dentro da variação entre sementes (desvio de até 0,06).
2. **Na retinopatia, HYBRID e ALWAYS3 erram menos que o COMMON** quando o teste é uma base nova: no Messidor2, 165 e 138 retinopatias escapam por semente, contra 205 do COMMON; no IDRiD, 1,3 contra 7,7. É o único lugar onde os filtros específicos fazem diferença consistente.
3. **O HYBRID tem o melhor custo-benefício:** acerto igual ou melhor que o COMMON e é a arquitetura mais barata. O ALWAYS3 custa 20% a 70% mais para empatar com o HYBRID.
4. **O recorte do disco não se paga na média:** custa 2,8 a 4,7 vezes mais e só ajudou no PAPILA (AUC 0,62 → 0,78). No REFUGE, ORIGA e G1020 empatou ou piorou.
5. **O glaucoma não generaliza entre bases:** AUC 0,50 no G1020 (nível do acaso) e especificidade de 4% a 35% com 95% de sensibilidade. A validação nas bases de treino dava 0,70 a 0,86, ou seja, o limiar não se transfere. O G1020 é conhecido por rótulos clínicos difíceis; a imagem sozinha (fundo de olho) não basta para esse rótulo. Nenhuma arquitetura de pré-processamento resolve isso.
6. **RDR com IDRiD de treino** (516 imagens) não basta para o Messidor2: o tamanho da base de treino pesa mais que a arquitetura.

## Nota de 23/12/2026

A linha "Glaucoma, teste G1020" não mede o modelo: os rótulos dessa base não correspondem (relatório 20, D13). O estudo de glaucoma sem o G1020 está no relatório 21.

## Próximos passos

- Adotar o **HYBRID** como arquitetura base (menor custo, acerto igual ou melhor).
- Glaucoma: avaliar sem o G1020 no treino (rótulo ruidoso) e com AIROGS/LAG, que trazem milhares de casos.
- RDR: incluir APTOS, DDR ou EyePACS no treino para que a diferença entre arquiteturas não seja dominada pela falta de dados.
- Medir no Raspberry Pi 4 o HYBRID e o ALWAYS3 com a rede (`oio.bat raspberry`).
