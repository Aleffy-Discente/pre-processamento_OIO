# 25. Mais doentes e o recorte do disco melhoram o glaucoma em base nova?

**Data:** 28/12/2026. RTX 4050 Laptop, sementes 42/43/44, `oio.bat glaucoma_lag --exigir-gpu`, 42 treinos em 67 min, `finished_ok: true`. Código no commit `6cbb449`; resultados ainda sem commit. Saídas em `results/multibase/glaucoma_lag_v1/`.

**Resposta curta:** no LAG, base nunca usada, o recorte do disco sozinho empata em AUC com a foto inteira. Juntar os dois (`DUAS`) subiu a AUC em 0,019. Usar o LAG no treino só teve efeito a favor no REFUGE e piorou o PAPILA.

Braços: `INTEIRA` (foto inteira, HYBRID), `DISCO25` (recorte de 2,5 diâmetros do disco), `DUAS` (média das notas dos dois). `_COM_LAG`: o LAG também no treino. Rede: EfficientNet-B0 a 224 px.

## LAG como teste (1708 doentes, 3142 saudáveis)

| Braço | AUC | Desvio | FN médio | Sensibilidade | Especificidade |
|---|---|---|---|---|---|
| `INTEIRA` | 0,885 | 0,007 | 34,0 | 0,980 | 0,282 |
| `DISCO25` | 0,885 | 0,009 | 86,3 | 0,949 | 0,433 |
| `DUAS` | 0,904 | 0,006 | 84,0 | 0,951 | 0,504 |

Limiar da validação (alvo de sensibilidade 0,95). `INTEIRA` e `DISCO25` estão em pontos de operação diferentes, por isso os FN não se comparam direto. A especificidade varia muito entre sementes (`INTEIRA`: 0,14 a 0,37; `DUAS`: 0,35 a 0,65).

## Com e sem o LAG no treino (AUC)

| Base de teste | `DISCO25` | `DISCO25_COM_LAG` | Diferença (IC95%) | `INTEIRA` | `INTEIRA_COM_LAG` |
|---|---|---|---|---|---|
| ORIGA | 0,770 | 0,756 | −0,015 (−0,055 a 0,020), empate | 0,747 | 0,783 |
| PAPILA | 0,799 | 0,687 | −0,113 (−0,208 a −0,048), piora | 0,759 | 0,792 |
| REFUGE | 0,887 | 0,936 | +0,048 (0,014 a 0,081), melhora | 0,796 | 0,899 |

Com o limiar da validação, o LAG no treino aumenta os FN da foto inteira: ORIGA 1,0 para 63,7 (de 168), PAPILA 1,0 para 14,3 (de 83) e REFUGE 5,3 para 20,0 (de 79). A especificidade sobe junto.

## Critério de leitura do plano P05

| Leitura | Resultado | Consequência prevista no plano |
|---|---|---|
| G1. com × sem LAG, no `DISCO25` | não (1 de 3 bases) | o limite não é só quantidade de doentes |
| G2. `DISCO25` × `INTEIRA`, no LAG | não: −0,000 (−0,014 a 0,003) | manter a HYBRID sem recorte (D12) |
| G3. `DUAS` × `DISCO25`, no LAG | **a favor**: +0,019 (0,013 a 0,019) | propor duas passagens e medir no Pi |
| G4. especificidade ≥ 0,50 com 95% de sensibilidade em ≥ 3 das 4 bases | não (2 de 4: LAG 0,524 e REFUGE 0,614) | falta separar melhor doentes e saudáveis |

G4 usa a curva ROC do próprio teste e é só descritiva.

## Observações

Contas extras sobre `all_predictions.csv`, feitas depois de ver o resultado.

- **Tamanho do arquivo no LAG.** A auditoria mostrou que ele sozinho separa as classes (AUC 0,825). Dentro de cada terço de tamanho, a AUC fica entre 0,82 e 0,89:

| Terço (fotos / doentes) | `INTEIRA` | `DISCO25` | `DUAS` |
|---|---|---|---|
| pequeno (1617 / 1077) | 0,823 | 0,854 | 0,861 |
| médio (1616 / 546) | 0,853 | 0,873 | 0,885 |
| grande (1617 / 85) | 0,869 | 0,837 | 0,880 |

- **`INTEIRA` e `DUAS`:** a diferença de 0,019 também aparece sobre a foto inteira (0,904 × 0,885), comparação fora do plano.
- **G1 com o recorte e com a foto inteira discordam** no ORIGA e no PAPILA.

## Interpretação e hipóteses

- **Interpretação:** o ganho do recorte visto nas três bases antigas (relatórios 22 e 23) não se repetiu na confirmação em AUC. No F1 do LAG, o recorte ficou acima (0,745 × 0,645).
- **Hipótese:** o recorte pesa menos no LAG porque as fotos já vêm recortadas e a foto inteira mostra menos retina.
- **Hipótese:** a piora no PAPILA com o LAG vem da escala diferente do disco (um único `fov_degrees` de 28,5 para todo o LAG) ou do fato de o LAG responder pela maior parte do treino e da validação.

## Limitações

- O LAG não informa paciente nem olho: os dois olhos podem cair em partes diferentes quando ele está no treino.
- O rótulo do LAG usa pressão do olho e campo visual, que a foto não mostra.
- A escala do disco no LAG foi aprovada perto do limite (erro de 14,1% para um máximo de 15%).
- ORIGA, PAPILA e REFUGE já tinham sido usadas; G1 é exploratória.
- Custo no Raspberry Pi 4 não medido. `DUAS` exige duas passagens pela rede, além do recorte.

## Conclusões

1. **O recorte do disco sozinho não se confirmou** em base nova, pela AUC.
2. **Foto inteira e recorte se completam** no LAG (+0,019), um ganho pequeno com cerca do dobro das passagens pela rede.
3. **Mais doentes no treino não resolveu:** melhora no REFUGE, empate no ORIGA e piora no PAPILA com o recorte.
4. **A meta de 95% de sensibilidade com 50% de especificidade** não é atingida no ORIGA nem no PAPILA.
5. **O limiar continua sem se transferir.**

## Próximos passos

- Humano: decidir a D21 (relatório 09).
- Medir `INTEIRA`, `DISCO25` e `DUAS` no Raspberry Pi 4 antes de adotar duas passagens.
- Planejar o estudo de ajuste do limiar; conversar com o orientador sobre o que a foto permite detectar (Q12 do P05).
- AIROGS: pelo plano, dependia de G1, que não passou.
