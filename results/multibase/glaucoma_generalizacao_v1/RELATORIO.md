# Glaucoma: por que nao generaliza entre bases (P01)

Exploratorio: as tres bases ja foram vistas no v1. Limiar escolhido SO na validacao.
`dentro` = teste interno de base que estava no treino; `fora` = base nunca vista.
Controles, nunca candidatos: SEM_DISCO, BORRADA.

## Criterio de leitura

Regra de efeito: a diferenca media e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. Diferenca = braco_a - braco_b.

| Comparacao | Se... | Entao... |
|---|---|---|
| C1. SEM_DISCO, dentro | AUC >= 0,70 | a rede acerta sem ver o disco: ha pista da base ou fora do disco |
| C2. BORRADA, dentro | AUC >= 0,70 | cor e iluminacao bastam: "jeitinho" confirmado; se C1 e C2 < 0,60, a hipotese perde forca |
| C3. queda dentro -> fora, HYBRID x HYBRID_DISCO | a queda do recorte e menor | o recorte remove pista da base; perder AUC dentro e esperado |
| C4. HYBRID_DISCO x HYBRID, fora | efeito em >= 2 das 3 bases | propor o recorte (ou descarta-lo, conforme o sinal); empate: manter HYBRID |
| C5. ALWAYS3_DISCO x HYBRID_DISCO, fora | sem retorno e melhor | o retorno a imagem inteira atrapalha |
| C6. COMMON_DISCO x ALWAYS3_DISCO, fora | sem CLAHE e melhor | o CLAHE no recorte atrapalha |
| C7. DISCO_25 x ALWAYS3_DISCO, fora | 2,5 DD e melhor | 4 DD era largo demais |
| C8. com x sem aumento (HYBRID e HYBRID_DISCO), fora | com aumento e melhor em >= 2 das 3 bases | propor o aumento como padrao |
| C9. revisao visual dos recortes | erro de disco > 10% numa base | o detector e causa provavel naquela base |

## Bases e descarte

```
  base  rotuladas  faltando  incertos  usadas  positivos
REFUGE        800         0         0     800         80
 ORIGA        650         0         0     650        168
PAPILA        420         0        68     420         87
```

```
  base  rotulo  antes  muito_escura  borrada_revista  depois
 ORIGA       0    482             0                0     482
 ORIGA       1    168             0                0     168
PAPILA       0    333            11                0     322
PAPILA       1     87             4                0      83
REFUGE       0    720             1                0     719
REFUGE       1     80             1                0      79
```

## AUC dentro e fora (media das sementes)

```
  base                braco  auc_dentro  dentro_ic95_baixo  dentro_ic95_alto  auc_fora_mesmas  auc_fora  queda  sementes
 ORIGA        ALWAYS3_DISCO       0.745              0.661             0.851            0.736     0.734  0.010         3
 ORIGA              BORRADA       0.590              0.528             0.720            0.568     0.543  0.022         3
 ORIGA         COMMON_DISCO       0.782              0.691             0.881            0.795     0.757 -0.013         3
 ORIGA             DISCO_25       0.786              0.694             0.884            0.741     0.742  0.044         3
 ORIGA               HYBRID       0.764              0.667             0.860            0.662     0.696  0.102         3
 ORIGA       HYBRID-SEM_AUG       0.734              0.637             0.837            0.695     0.696  0.039         3
 ORIGA         HYBRID_DISCO       0.756              0.670             0.859            0.727     0.725  0.030         3
 ORIGA HYBRID_DISCO-SEM_AUG       0.765              0.686             0.862            0.686     0.696  0.079         3
 ORIGA            SEM_DISCO       0.720              0.632             0.819            0.582     0.596  0.138         3
PAPILA        ALWAYS3_DISCO       0.782              0.609             0.937            0.808     0.761 -0.027         3
PAPILA              BORRADA       0.623              0.545             0.784            0.497     0.534  0.125         3
PAPILA         COMMON_DISCO       0.788              0.627             0.943            0.800     0.732 -0.012         3
PAPILA             DISCO_25       0.859              0.777             0.957            0.808     0.788  0.051         3
PAPILA               HYBRID       0.822              0.699             0.942            0.814     0.785  0.008         3
PAPILA       HYBRID-SEM_AUG       0.807              0.704             0.931            0.710     0.728  0.097         3
PAPILA         HYBRID_DISCO       0.782              0.623             0.938            0.811     0.767 -0.028         3
PAPILA HYBRID_DISCO-SEM_AUG       0.818              0.729             0.940            0.827     0.776 -0.009         3
PAPILA            SEM_DISCO       0.686              0.561             0.844            0.580     0.592  0.106         3
REFUGE        ALWAYS3_DISCO       0.924              0.873             0.984            0.794     0.803  0.130         3
REFUGE              BORRADA       0.637              0.654             0.877            0.568     0.652  0.069         3
REFUGE         COMMON_DISCO       0.923              0.875             0.977            0.713     0.776  0.210         3
REFUGE             DISCO_25       0.939              0.894             0.986            0.855     0.872  0.084         3
REFUGE               HYBRID       0.891              0.796             0.984            0.743     0.782  0.148         3
REFUGE       HYBRID-SEM_AUG       0.899              0.820             0.988            0.744     0.789  0.155         3
REFUGE         HYBRID_DISCO       0.921              0.865             0.985            0.788     0.802  0.133         3
REFUGE HYBRID_DISCO-SEM_AUG       0.883              0.807             0.974            0.690     0.768  0.193         3
REFUGE            SEM_DISCO       0.879              0.845             0.961            0.693     0.710  0.186         3
```

`auc_fora_mesmas` usa as mesmas imagens de `auc_dentro`; queda = auc_dentro - auc_fora_mesmas.
IC95% por reamostragem de grupos sobre a nota media das sementes. Poucos doentes no teste interno:
nao concluir por uma base so.

## Comparacoes (C3 a C8)

```
comparacao  metrica   base       braco_a              braco_b  media_a  media_b  diferenca  maior_desvio mesmo_sinal veredito  ic95_baixo  ic95_alto  sementes
        C3    queda  ORIGA  HYBRID_DISCO               HYBRID    0.030    0.102     -0.072         0.012         sim   efeito      -0.175      0.036         3
        C3    queda PAPILA  HYBRID_DISCO               HYBRID   -0.028    0.008     -0.036         0.037         sim   empate      -0.116      0.049         3
        C3    queda REFUGE  HYBRID_DISCO               HYBRID    0.133    0.148     -0.015         0.039         nao   empate      -0.099      0.085         3
        C4 auc_fora  ORIGA  HYBRID_DISCO               HYBRID    0.725    0.696      0.029         0.020         sim   efeito      -0.025      0.068         3
        C4 auc_fora PAPILA  HYBRID_DISCO               HYBRID    0.767    0.785     -0.018         0.043         nao   empate      -0.078      0.028         3
        C4 auc_fora REFUGE  HYBRID_DISCO               HYBRID    0.802    0.782      0.020         0.024         nao   empate      -0.020      0.041         3
        C5 auc_fora  ORIGA ALWAYS3_DISCO         HYBRID_DISCO    0.734    0.725      0.010         0.020         nao   empate      -0.001      0.025         3
        C5 auc_fora PAPILA ALWAYS3_DISCO         HYBRID_DISCO    0.761    0.767     -0.007         0.019         sim   empate      -0.025      0.006         3
        C5 auc_fora REFUGE ALWAYS3_DISCO         HYBRID_DISCO    0.803    0.802      0.001         0.012         nao   empate      -0.004      0.012         3
        C6 auc_fora  ORIGA  COMMON_DISCO        ALWAYS3_DISCO    0.757    0.734      0.023         0.016         sim   efeito      -0.008      0.039         3
        C6 auc_fora PAPILA  COMMON_DISCO        ALWAYS3_DISCO    0.732    0.761     -0.028         0.045         nao   empate      -0.059      0.007         3
        C6 auc_fora REFUGE  COMMON_DISCO        ALWAYS3_DISCO    0.776    0.803     -0.027         0.040         nao   empate      -0.052     -0.009         3
        C7 auc_fora  ORIGA      DISCO_25        ALWAYS3_DISCO    0.742    0.734      0.008         0.016         sim   empate      -0.016      0.039         3
        C7 auc_fora PAPILA      DISCO_25        ALWAYS3_DISCO    0.788    0.761      0.027         0.033         nao   empate      -0.027      0.106         3
        C7 auc_fora REFUGE      DISCO_25        ALWAYS3_DISCO    0.872    0.803      0.069         0.012         sim   efeito       0.032      0.108         3
        C8 auc_fora  ORIGA        HYBRID       HYBRID-SEM_AUG    0.696    0.696      0.000         0.019         nao   empate      -0.045      0.029         3
        C8 auc_fora PAPILA        HYBRID       HYBRID-SEM_AUG    0.785    0.728      0.057         0.056         sim   efeito      -0.055      0.062         3
        C8 auc_fora REFUGE        HYBRID       HYBRID-SEM_AUG    0.782    0.789     -0.007         0.026         nao   empate      -0.028      0.025         3
        C8 auc_fora  ORIGA  HYBRID_DISCO HYBRID_DISCO-SEM_AUG    0.725    0.696      0.029         0.027         nao   empate      -0.017      0.056         3
        C8 auc_fora PAPILA  HYBRID_DISCO HYBRID_DISCO-SEM_AUG    0.767    0.776     -0.008         0.025         nao   empate      -0.050      0.026         3
        C8 auc_fora REFUGE  HYBRID_DISCO HYBRID_DISCO-SEM_AUG    0.802    0.768      0.033         0.038         sim   empate      -0.003      0.057         3
```

Em C3 a metrica e a queda: diferenca negativa = o recorte cai menos.

## Base externa, alvo de sensibilidade 0.95 (media das sementes)

```
  base                braco   auc     fn  n_pos  doentes_descartados  sensibilidade  especificidade  sementes
 ORIGA        ALWAYS3_DISCO 0.734 17.333    168                    0          0.897           0.285         3
 ORIGA              BORRADA 0.543 13.667    168                    0          0.919           0.080         3
 ORIGA         COMMON_DISCO 0.757 11.000    168                    0          0.935           0.268         3
 ORIGA             DISCO_25 0.742  9.333    168                    0          0.944           0.290         3
 ORIGA               HYBRID 0.696 28.667    168                    0          0.829           0.353         3
 ORIGA       HYBRID-SEM_AUG 0.696 11.667    168                    0          0.931           0.212         3
 ORIGA         HYBRID_DISCO 0.725  7.333    168                    0          0.956           0.197         3
 ORIGA HYBRID_DISCO-SEM_AUG 0.696 15.000    168                    0          0.911           0.246         3
 ORIGA            SEM_DISCO 0.596 17.333    168                    0          0.897           0.158         3
PAPILA        ALWAYS3_DISCO 0.761 19.333     83                    4          0.767           0.560         3
PAPILA              BORRADA 0.534  0.000     83                    4          1.000           0.002         3
PAPILA         COMMON_DISCO 0.732  8.667     83                    4          0.896           0.247         3
PAPILA             DISCO_25 0.788 28.000     83                    4          0.663           0.771         3
PAPILA               HYBRID 0.785  0.000     83                    4          1.000           0.006         3
PAPILA       HYBRID-SEM_AUG 0.728  0.000     83                    4          1.000           0.003         3
PAPILA         HYBRID_DISCO 0.767 13.333     83                    4          0.839           0.475         3
PAPILA HYBRID_DISCO-SEM_AUG 0.776  2.667     83                    4          0.968           0.172         3
PAPILA            SEM_DISCO 0.592  0.000     83                    4          1.000           0.000         3
REFUGE        ALWAYS3_DISCO 0.803 14.667     79                    1          0.814           0.541         3
REFUGE              BORRADA 0.652  1.333     79                    1          0.983           0.134         3
REFUGE         COMMON_DISCO 0.776 13.667     79                    1          0.827           0.431         3
REFUGE             DISCO_25 0.872 14.333     79                    1          0.819           0.733         3
REFUGE               HYBRID 0.782  5.667     79                    1          0.928           0.242         3
REFUGE       HYBRID-SEM_AUG 0.789 10.000     79                    1          0.873           0.478         3
REFUGE         HYBRID_DISCO 0.802 10.667     79                    1          0.865           0.475         3
REFUGE HYBRID_DISCO-SEM_AUG 0.768 14.000     79                    1          0.823           0.530         3
REFUGE            SEM_DISCO 0.710 16.667     79                    1          0.789           0.492         3
```

`fn` = glaucoma chamado de normal, entre os `n_pos` avaliados. `doentes_descartados` sairam antes do
teste e nao entram no `fn`.

## Referencia: v1 nas mesmas imagens

```
  base        braco   auc    fn  n_pos  especificidade  sementes
 ORIGA       HYBRID 0.732 1.333    168           0.044         3
 ORIGA HYBRID_DISCO 0.720 4.667    168           0.079         3
PAPILA       HYBRID 0.667 0.000     83           0.007         3
PAPILA HYBRID_DISCO 0.726 0.333     83           0.068         3
REFUGE       HYBRID 0.762 6.667     79           0.264         3
REFUGE HYBRID_DISCO 0.775 9.000     79           0.349         3
```

So contexto: divisao, bases de treino, aumento e epocas tambem mudaram; a diferenca nao tem causa unica.

## Epocas

0 de 81 treinos tiveram a melhor epoca nas 2 ultimas permitidas (30).

## Revisao dos recortes (C9)

Pendente: preencha a revisao dos recortes.
