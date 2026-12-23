# 22. Localizar o disco sem erro melhora a triagem de glaucoma?

**Data:** 23/12/2026. RTX 4050 Laptop, sementes 42/43/44, `oio.bat disco_teto --exigir-gpu`, 45 treinos em 15 min, `finished_ok: true`. Código e resultados ainda sem commit (base `111b92d`). Saídas em `results/multibase/disco_teto_v1/`.

**Resposta curta:** não o bastante para justificar um detector novo agora. No recorte de 2,5 DD (diâmetros do disco), a posição correta não superou a do detector atual em nenhuma base, e nenhum braço chegou a 95% de sensibilidade com 50% de especificidade. Esse mesmo recorte superou a HYBRID no ORIGA e no REFUGE, **mesmo com o detector atual**. Resultado exploratório: as três bases já tinham sido vistas no v1 e no P01.

`AUTO` = recorte pelo detector atual. `MARCADO` = recorte na posição correta (marcação humana no ORIGA e no PAPILA; máscaras dos especialistas no REFUGE). `MARCADO` é teto, não política implantável.

## Base externa (limiar da validação, alvo de sensibilidade 0,95)

AUC / FN médio por semente / especificidade. Doentes avaliados: ORIGA 168, PAPILA 83, REFUGE 79.

| Braço | ORIGA | PAPILA | REFUGE |
|---|---|---|---|
| HYBRID | 0,696 / 31,3 / 0,40 | 0,775 / 0,0 / 0,00 | 0,777 / 3,7 / 0,18 |
| AUTO_25 | 0,748 / 11,3 / 0,33 | 0,789 / 24,3 / 0,74 | 0,868 / 15,3 / 0,74 |
| AUTO_40 | 0,717 / 24,7 / 0,32 | 0,763 / 19,7 / 0,58 | 0,805 / 13,7 / 0,53 |
| MARCADO_25 | 0,743 / 18,3 / 0,40 | 0,749 / 26,0 / 0,66 | 0,875 / 7,7 / 0,57 |
| MARCADO_40 | 0,730 / 14,3 / 0,26 | 0,778 / 4,3 / 0,23 | 0,827 / 4,7 / 0,26 |

Compare FN só ao lado da especificidade. Os 0 FN da HYBRID no PAPILA não são mérito: ela chama quase todos de doentes.

## Critério de leitura do plano P03

Efeito = diferença média de AUC maior que o maior desvio entre sementes, com o mesmo sinal nas três.

| Leitura | ORIGA | PAPILA | REFUGE | Resposta |
|---|---|---|---|---|
| T1. `MARCADO_25` − `AUTO_25` | −0,005, empate | **−0,040, efeito contra** | +0,008, empate | **Não construir detector novo.** O limite de cima do IC95% fica abaixo de +0,05 nas três (0,016; −0,009; 0,047). |
| T2. `MARCADO_25` − `MARCADO_40` | +0,013, empate | −0,029, efeito | +0,049, efeito | **Sem largura melhor:** os dois efeitos têm sinais opostos. |
| T3. `MARCADO_25` − `HYBRID` | +0,047, efeito | −0,026, empate | +0,098, efeito | **O recorte vale a pena:** propor revisão de D12 e D14. No ORIGA, o IC95% inclui o zero (−0,012 a 0,083). |
| T4. `espec_roc95` do `MARCADO_25` | 0,21 | 0,12 | 0,23 | **Meta não atingida em nenhuma base.** O próximo passo é trazer mais dados, não mais filtros. |
| T5. Erro do detector, todas as fotos | 17,4% (113/649) | 10,6% (43/405) | 3,1% (25/798) | **Confirma C9** no ORIGA; no PAPILA, passa por pouco do limite de 10%. |

Apoio a T1, com 4 DD (`MARCADO_40` − `AUTO_40`): médias positivas nas três bases, mas efeito só no REFUGE (+0,022; IC95% −0,019 a 0,062).

`espec_roc95` é a especificidade no ponto da curva ROC do teste com 95% de sensibilidade (só descritiva). O maior valor de todos os braços foi 0,32 (`AUTO_25`, REFUGE).

## O que as tabelas do estudo não mostram

Contas extras sobre `all_predictions.csv`, **feitas depois de ver o resultado**. Servem para levantar hipóteses.

**1. O recorte com o detector atual já supera a HYBRID em duas bases.**

| `AUTO_25` − `HYBRID` | ORIGA | PAPILA | REFUGE |
|---|---|---|---|
| P03 | +0,052, efeito (IC95% 0,002 a 0,092) | +0,014, empate | +0,091, efeito (0,041 a 0,125) |
| P01 (`DISCO_25`) | +0,046, efeito (IC95% encosta no zero: 0,000 a 0,092) | +0,002, empate | +0,090, efeito (0,045 a 0,128) |

- O relatório 21 não fez essa comparação. O P01 usa as mesmas fotos, divisões e sementes, então **não é confirmação independente**.
- Isso atende, na letra, à condição de revisão de D12 (efeito favorável em 2 das 3 bases).

**2. O erro do detector pesa nas fotos em que acontece, mas isso não aparece na AUC geral.**

- **Observação:** nas 113 fotos do ORIGA com erro, a AUC do `AUTO_25` é 0,552, e ele chama de doentes 99% dos saudáveis. Com o disco correto, a AUC é 0,700 (IC95% da diferença: −0,038 a 0,297).
- **Observação:** o detector erra mais em doentes: 23,2% × 15,4% no ORIGA e 21,7% × 7,8% no PAPILA.
- **Hipótese:** como o erro é mais comum em doentes e o recorte errado recebe nota alta no ORIGA, o `AUTO` ganha acertos por um motivo que não é o disco. Isso esconderia parte do ganho do `MARCADO`.

## Foto sem disco localizável

- Nenhuma foto foi marcada como "sem disco"; uma, sem glaucoma, foi excluída pela pessoa (`ORIGA_531`). É um descarte além do D17.
- **A trava por confiança não resolve no ORIGA.** Com corte 3,5, ela barra 9 dos 113 erros e ainda aceita 43% das fotos com o disco coberto. No PAPILA, barra 40 dos 43 erros, mas recusa 27% das fotos corretas. No REFUGE, barra 15 dos 25 e recusa 16%.

## Limitações

- **As marcas do ORIGA e do PAPILA partem da sugestão do detector**, aceita sem mudança em 82% e 87% das fotos. Nessas fotos, os dois recortes são iguais: ali o estudo mede erros grosseiros, não a precisão fina. No REFUGE, onde a posição vem das máscaras, também não houve ganho.
- O controle das marcas passou no mínimo exigido: 36 de 40 a até 0,25 DD, com erro mediano do raio de 9,3%. As 4 reprovadas foram sugestões aceitas sem corrigir.
- No REFUGE, o raio do detector é 8% menor que o das máscaras. O `MARCADO` mistura as duas escalas no treino; **hipótese** para a perda no PAPILA.
- Só uma pessoa marcou. O custo do recorte de 2,5 DD não foi medido; no relatório 19, o recorte acrescentou 90 a 170 ms por imagem no PC.

## Conclusões

1. **Um detector novo não é a prioridade.** Com o disco na posição correta, a AUC externa não subiu com 2,5 DD e subiu pouco, só no REFUGE, com 4 DD.
2. **A meta de 95% / 50% está longe em todas as bases**, mesmo com o disco correto. O limite está em separar doentes de saudáveis, e não só no limiar.
3. **O recorte de 2,5 DD com o detector atual é o melhor candidato** frente à HYBRID: ganha AUC no ORIGA e no REFUGE e empata no PAPILA. Falta confirmar em base nova.
4. **Maior AUC não significou menos doentes perdidos:** no PAPILA, o `AUTO_25` perde 24,3 de 83 doentes, porque a sensibilidade cai de 0,96 na validação para 0,71.
5. **O detector erra em silêncio no ORIGA**, com confiança alta. A trava atual não protege o equipamento real.

## Próximos passos

- Humano: decidir a revisão de D12 e D14, a D18 e o registro da foto excluída (relatório 09).
- Trazer dados novos de glaucoma (AIROGS ou LAG) para aumentar o número de doentes no treino e confirmar `AUTO_25` × `HYBRID` em base nunca usada.
- Medir o custo do recorte de 2,5 DD no Raspberry Pi 4 antes de adotá-lo.
