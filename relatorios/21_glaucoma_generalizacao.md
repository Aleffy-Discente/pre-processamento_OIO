# 21. Por que o glaucoma não generaliza entre bases?

**Data:** 23/12/2026. RTX 4050 Laptop, sementes 42/43/44, `oio.bat glaucoma_generalizacao --exigir-gpu`, 81 treinos em 21 min, `finished_ok: true`. Código e resultados ainda sem commit (base `272c539`). Saídas em `results/multibase/glaucoma_generalizacao_v1/`.

**Resposta curta:** sem G1020, a HYBRID perde AUC em base nova no REFUGE e no ORIGA, e quase nada no PAPILA. O "jeitinho" por cor e iluminação não se confirmou. Nem o recorte do disco nem o aumento de dados mostraram efeito em pelo menos 2 das 3 bases. O limiar continua sem se transferir para parte das bases. Resultado exploratório: as três bases já tinham sido vistas no v1.

Treino e validação nas outras duas bases; "fora" é a base nunca vista. Descarte antes do treino: 17 fotos muito escuras (REFUGE 2, PAPILA 15), 5 com glaucoma. **Nenhuma borrada foi descartada**, porque `revisao.csv` não tem veredito nas três bases.

## Dentro e fora

| AUC | ORIGA | PAPILA | REFUGE |
|---|---:|---:|---:|
| HYBRID, dentro | 0,764 | 0,822 | 0,891 |
| HYBRID, fora (mesmas imagens) | 0,662 | 0,814 | 0,743 |
| Queda | 0,102 | 0,008 | 0,148 |
| `SEM_DISCO` (disco coberto), dentro | 0,720 | 0,686 | 0,879 |
| `BORRADA` (16 × 16), dentro | 0,590 | 0,623 | 0,637 |

O teste interno tem só 16 a 34 doentes por base; os intervalos são largos.

## Base externa (limiar da validação, alvo de sensibilidade 0,95)

AUC / FN médio por semente / especificidade. Doentes avaliados: ORIGA 168, PAPILA 83 (4 descartados), REFUGE 79 (1 descartado).

| Braço | ORIGA | PAPILA | REFUGE |
|---|---|---|---|
| HYBRID | 0,696 / 28,7 / 0,35 | 0,785 / 0,0 / 0,01 | 0,782 / 5,7 / 0,24 |
| HYBRID sem aumento | 0,696 / 11,7 / 0,21 | 0,728 / 0,0 / 0,00 | 0,789 / 10,0 / 0,48 |
| HYBRID_DISCO | 0,725 / 7,3 / 0,20 | 0,767 / 13,3 / 0,48 | 0,802 / 10,7 / 0,48 |
| HYBRID_DISCO sem aumento | 0,696 / 15,0 / 0,25 | 0,776 / 2,7 / 0,17 | 0,768 / 14,0 / 0,53 |
| ALWAYS3_DISCO | 0,734 / 17,3 / 0,29 | 0,761 / 19,3 / 0,56 | 0,803 / 14,7 / 0,54 |
| COMMON_DISCO | 0,757 / 11,0 / 0,27 | 0,732 / 8,7 / 0,25 | 0,776 / 13,7 / 0,43 |
| DISCO_25 | 0,742 / 9,3 / 0,29 | 0,788 / 28,0 / 0,77 | 0,872 / 14,3 / 0,73 |

FN e especificidade mudam juntos com o limiar: compare FN só ao lado da especificidade.

## Critério de leitura do plano P01

Efeito = diferença média maior que o maior desvio entre sementes, com o mesmo sinal nas três.

| Comparação | Resultado |
|---|---|
| C1. `SEM_DISCO` dentro ≥ 0,70 | **Sim** no ORIGA e no REFUGE; não no PAPILA (0,686). |
| C2. `BORRADA` dentro ≥ 0,70 | **Não** (0,59 a 0,64). |
| C3. o recorte cai menos que a HYBRID | Efeito só no ORIGA (0,030 × 0,102); IC95 inclui o zero. |
| C4. `HYBRID_DISCO` × `HYBRID`, fora | Efeito só no ORIGA (+0,029; IC95 inclui o zero). **Manter HYBRID.** |
| C5. com × sem retorno à imagem inteira | Empate nas três. |
| C6. sem × com CLAHE no recorte | Efeito só no ORIGA (+0,023); empate nas outras, com sinal contrário. |
| C7. recorte de 2,5 × 4 DD | Efeito só no REFUGE (+0,069; IC95 0,032 a 0,108); médias positivas nas três. |
| C8. com × sem aumento | Efeito só no PAPILA com a HYBRID (+0,057, desvio 0,056); demais empates. |
| C9. erro do detector de disco | **Pendente** (ver abaixo). |

- **Interpretação (C1):** o teste "dentro" tem uma base só, então a identidade da base não explica a AUC do `SEM_DISCO`. O sinal pode vir de achados fora do disco (fibras nervosas, atrofia peripapilar), de diferenças de captura entre doentes e não doentes dentro da base, ou de disco não coberto por erro do detector.
- **C9:** a planilha tem 15 recortes marcados `n` e 105 em branco; o script só conta respostas preenchidas. **Se** em branco significar "correto", o erro é 20,0% no ORIGA (8/40), 15,0% no PAPILA (6/40) e 2,5% no REFUGE (1/40), e o detector passa a ser causa provável no ORIGA e no PAPILA. Falta o revisor confirmar. O `detector_por_base.csv` atual (taxa 1,0) não vale.

## Limiar

- **Observação:** na HYBRID com o PAPILA fora, a AUC é 0,785, mas a especificidade é 0,01: o limiar chama quase todos de doentes. Os 0 FN não são mérito.
- **Observação:** a sensibilidade cai mais de 0,10 da validação para o teste na HYBRID (ORIGA), em `HYBRID_DISCO`, `ALWAYS3_DISCO` e `DISCO_25` (PAPILA) e em vários braços no REFUGE.

## Comparação com o v1

v1 recalculado nas mesmas imagens, HYBRID: AUC 0,732 no ORIGA, 0,667 no PAPILA e 0,762 no REFUGE; agora 0,696, 0,785 e 0,782. Divisão, bases de treino, aumento, descarte e épocas mudaram juntos, então a diferença não tem causa única. O estudo não mede o efeito do descarte nem o do G1020.

## Conclusões

1. **A queda em base nova continua, mas depende da base:** 0,148 no REFUGE, 0,102 no ORIGA e 0,008 no PAPILA.
2. **Cor e iluminação não bastam para acertar** (C2). Há sinal fora do disco em duas bases (C1), de origem ainda não identificada.
3. **O recorte de 4 DD não se paga:** não atingiu o critério e custa cerca de três vezes a HYBRID (relatório 19).
4. **O recorte de 2,5 DD é o melhor candidato a investigar**, sobretudo no REFUGE. É um achado em uma base só, e o FN no alvo 0,95 é alto no PAPILA.
5. **O aumento de dados não mostrou ganho nem prejuízo consistente** em AUC.
6. **O limiar não se transfere** com segurança; um equipamento novo precisaria de calibração local.

## Próximos passos

- Humano: confirmar se os recortes em branco estão corretos; depois, `oio.bat glaucoma_generalizacao --resumir-revisao`.
- Humano: decidir D14 (relatório 09).
- Se o detector errar mais de 10% no ORIGA e no PAPILA, corrigi-lo antes de concluir sobre o recorte.
- Confirmar o `DISCO_25` numa base nunca usada (AIROGS ou LAG).
- Estudar calibração do limiar com poucas imagens locais.

## Complementação de 23/12/2026: revisão dos recortes (C9)

O revisor confirmou que os recortes deixados em branco estavam corretos. A planilha foi completada com `s` e resumida com `oio.bat glaucoma_generalizacao --resumir-revisao` (`detector_por_base.csv`). Isto substitui o "Pendente" da linha C9 acima; o `RELATORIO.md` do estudo foi gerado antes e ainda diz pendente.

| Base | Recortes revisados | Erros do detector | Taxa | Com glaucoma | Sem glaucoma |
|---|---:|---:|---:|---:|---:|
| ORIGA | 40 | 8 | 20,0% | 3/13 | 5/27 |
| PAPILA | 40 | 6 | 15,0% | 2/11 | 4/29 |
| REFUGE | 40 | 1 | 2,5% | 0/7 | 1/33 |

- **Observação:** ORIGA e PAPILA passam do limite de 10% do critério C9.
- **Interpretação:** pelo critério do plano, o detector de disco é causa provável do problema nessas duas bases. Isso enfraquece a leitura dos braços com recorte (`_DISCO`, `DISCO_25`) e do `SEM_DISCO` nelas: onde o detector erra, o disco pode ficar fora do recorte ou descoberto.
- **Hipótese:** corrigir o detector melhora os braços com recorte no ORIGA e no PAPILA.
