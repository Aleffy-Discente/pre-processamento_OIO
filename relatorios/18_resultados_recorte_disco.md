# 18. Resultados do recorte do disco e correção do REFUGE

**Data:** 15/12/2026. Treino na GPU local (RTX 4050), sementes 42, 43 e 44. Saídas em `results/gondar/recorte_disco_v1/`, `results/refuge/detector_disco/` e `results/refuge/glaucoma_binario_v1/`.

## Detector do disco (REFUGE, 1.200 imagens)

- Acerto (centro a menos de 0,5 DD da máscara): **97,3%**; mediana 0,19 DD; ~114 ms por imagem. Semelhante em glaucoma (96,7%) e normal (97,3%), Zeiss (96,0%) e Canon (97,9%).
- A trava de confiança 2,5 quase não bloqueia nada (0,4%). Calibrado em treino + validação: **3,5 bloqueia 15 dos 24 erros e 15% das imagens**. Recomendação: `min_confidence = 3,5` para o `HYBRID_DISCO`.

## Etapa A: Gondar, 4 pastas (teste, 151 glaucomas)

| Política | glaucoma → normal (média de 3 sementes) | F1 macro |
|---|---:|---:|
| ALWAYS3 | 20,7 | 92,6 |
| ALWAYS3_DISCO | 20,0 | 93,7 |
| HYBRID | 23,0 | 93,3 |
| HYBRID_DISCO | 23,3 | 92,6 |
| COMMON | 23,0 | 92,9 |
| COMMON_DISCO | **30,7** | 92,5 |

- O recorte não reduziu os falsos negativos. `COMMON_DISCO` piorou. As diferenças de F1 estão dentro do ruído entre sementes.
- **Quase todos os falsos negativos vêm das 42 imagens de glaucoma em 512 × 512** (mesmo tamanho das normais): recall de 45% a 53%, em qualquer política (28% no `COMMON_DISCO`). Nas imagens 256 × 256, que só existem em glaucoma, o recall é 99%. O modelo reconhece glaucoma pela resolução da foto; o F1 de 93% esconde isso (ver relatório 13).

## Etapa B v1: REFUGE na divisão oficial

- AUC de validação ≈ 0,5 em todas as políticas e sementes; para atingir 95% de sensibilidade o limiar marcou quase todos os normais (especificidade ≈ 0). **Resultado inválido.**
- **Causa encontrada:** o rótulo de glaucoma da validação oficial no `labels.csv` local veio do metadado do SMDG (`REFUGE1-val`) e **não corresponde às imagens**. Com as máscaras dos especialistas, a razão vertical escavação/disco (vCDR) tem AUC 0,938 no treino e 0,946 no teste, mas **0,52 na validação**. Como o limiar é escolhido na validação, toda a Etapa B v1 ficou comprometida.
- Ação para a equipe: corrigir ou descartar os rótulos de glaucoma da validação do REFUGE no `labels.csv` (os outros estudos que usam o REFUGE também são afetados).

## Etapa B v2 (preparada, aguardando treino)

- Divisão v2 (`src/refuge.py::resplit`): descarta a validação oficial e divide treino + teste oficiais (800 imagens, 80 glaucomas) em 60/20/20, estratificado por câmera × glaucoma. Cada partição tem Zeiss e Canon. Teste: 160 imagens, 16 glaucomas (cada falso negativo = 6,25 pontos de sensibilidade).
- Referência sem treino, vCDR das máscaras (`VCDR_MASCARA`): AUC 0,945 na validação e **0,919 no teste**. No alvo 0,95: sensibilidade 93,8% (1 FN), especificidade 55,6% (64 FP). No alvo 0,90: 81,2% (3 FN), especificidade 91%.
- `DISCO_MASCARA`: mesma rede, recorte centrado no disco da máscara. Mostra o teto do recorte sem erro do detector.
- Comando: `oio.bat glaucoma_binario --exigir-gpu`. Para repetir o v1: `--split oficial`.

## Critério de leitura do v2

Se `COMMON_DISCO` ficar perto de `DISCO_MASCARA`, o detector não é o gargalo. Se ambos ficarem bem abaixo da vCDR, o problema é a rede ou o volume de dados (48 glaucomas no treino), e o próximo passo é trazer mais bases (ORIGA, G1020, PAPILA).
