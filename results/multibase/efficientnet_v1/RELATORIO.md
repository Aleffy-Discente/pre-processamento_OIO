# EfficientNet-B0 x MobileNetV3-Small nas tres doencas (P04)

Exploratorio: as seis bases ja foram testadas em estudos anteriores. Cada base e o teste uma vez;
na DMRI (so ADAM) o teste e interno. Limiar e candidato saem SO da validacao.

## Criterio de leitura

Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. A favor na doenca: efeito a favor em >= 2 das 3 bases (glaucoma),
nas 2 bases (retinopatia) ou no teste interno do ADAM (DMRI).

| Leitura | Se... | Entao... |
|---|---|---|
| E1. B0_224 x MNV3_224 | a favor | a rede atual limitava o acerto |
| E2. B0_384 x B0_224 | a favor | usar 384 px nos proximos estudos dessa doenca |
| E3. B0_384_OUTRAS x B0_384 | a favor | faltavam fotos: treinar as doencas juntas e priorizar bases novas |
| E4. B0_224_DISCO25 x B0_224 | a favor | o ganho do recorte tambem aparece na B0 |
| E5. candidato x MNV3_224 | a favor | propor o candidato como rede da doenca e medir no Raspberry Pi |

Candidato: maior AUC media de VALIDACAO; se um braco mais barato ficar a ate um desvio dele, vale o mais barato.

## Leitura por doenca (AUC)

```
  tarefa comparacao        braco_a  braco_b  bases_a_favor  bases_avaliadas  necessarias resposta
glaucoma         E1         B0_224 MNV3_224              0                3            2      nao
glaucoma         E2         B0_384   B0_224              0                3            2      nao
glaucoma         E3  B0_384_OUTRAS   B0_384              0                3            2      nao
glaucoma         E4 B0_224_DISCO25   B0_224              3                3            2  a favor
glaucoma         E5         B0_224 MNV3_224              0                3            2      nao
     rdr         E1         B0_224 MNV3_224              1                2            2      nao
     rdr         E2         B0_384   B0_224              1                2            2      nao
     rdr         E3  B0_384_OUTRAS   B0_384              0                2            2      nao
     rdr         E5         B0_384 MNV3_224              1                2            2      nao
     amd         E1         B0_224 MNV3_224              1                1            1  a favor
     amd         E2         B0_384   B0_224              0                1            1      nao
     amd         E3  B0_384_OUTRAS   B0_384              0                1            1      nao
     amd         E5         B0_384 MNV3_224              1                1            1  a favor
```

## Resultado no teste (media das sementes)

```
  tarefa      base          braco   auc  auc_dp  auprc    f1  f1_dp  sensibilidade  especificidade     fn  n_pos  n_neg  sementes
     amd      ADAM         B0_224 0.970   0.003  0.917 0.828  0.034          0.933           0.889  3.333     50    177         3
     amd      ADAM         B0_384 0.970   0.003  0.921 0.797  0.036          0.960           0.842  2.000     50    177         3
     amd      ADAM  B0_384_OUTRAS 0.964   0.006  0.915 0.833  0.014          0.887           0.925  5.667     50    177         3
     amd      ADAM       MNV3_224 0.951   0.003  0.873 0.744  0.020          0.907           0.815  4.667     50    177         3
glaucoma     ORIGA         B0_224 0.747   0.017  0.523 0.511  0.022          0.994           0.038  1.000    168    482         3
glaucoma     ORIGA B0_224_DISCO25 0.770   0.003  0.536 0.496  0.016          0.966           0.252  5.667    168    482         3
glaucoma     ORIGA         B0_384 0.754   0.028  0.521 0.441  0.050          0.982           0.098  3.000    168    482         3
glaucoma     ORIGA  B0_384_OUTRAS 0.728   0.011  0.516 0.503  0.031          0.938           0.142 10.333    168    482         3
glaucoma     ORIGA       MNV3_224 0.728   0.019  0.482 0.457  0.013          0.976           0.072  4.000    168    482         3
glaucoma    PAPILA         B0_224 0.759   0.036  0.524 0.502  0.053          0.988           0.037  1.000     83    322         3
glaucoma    PAPILA B0_224_DISCO25 0.799   0.007  0.578 0.458  0.093          0.960           0.229  3.333     83    322         3
glaucoma    PAPILA         B0_384 0.788   0.016  0.514 0.440  0.043          1.000           0.051  0.000     83    322         3
glaucoma    PAPILA  B0_384_OUTRAS 0.783   0.017  0.506 0.465  0.015          1.000           0.041  0.000     83    322         3
glaucoma    PAPILA       MNV3_224 0.787   0.021  0.576 0.493  0.114          1.000           0.000  0.000     83    322         3
glaucoma    REFUGE         B0_224 0.796   0.032  0.473 0.476  0.060          0.932           0.175  5.333     79    719         3
glaucoma    REFUGE B0_224_DISCO25 0.887   0.007  0.641 0.569  0.095          0.979           0.211  1.667     79    719         3
glaucoma    REFUGE         B0_384 0.823   0.014  0.511 0.465  0.093          0.962           0.195  3.000     79    719         3
glaucoma    REFUGE  B0_384_OUTRAS 0.809   0.000  0.441 0.395  0.089          0.869           0.466 10.333     79    719         3
glaucoma    REFUGE       MNV3_224 0.768   0.021  0.439 0.325  0.063          0.987           0.048  1.000     79    719         3
     rdr     IDRiD         B0_224 0.886   0.031  0.911 0.865  0.010          0.998           0.148  0.667    321    191         3
     rdr     IDRiD         B0_384 0.884   0.043  0.913 0.862  0.006          0.995           0.370  1.667    321    191         3
     rdr     IDRiD  B0_384_OUTRAS 0.899   0.015  0.932 0.876  0.011          0.994           0.382  2.000    321    191         3
     rdr     IDRiD       MNV3_224 0.916   0.008  0.950 0.854  0.004          1.000           0.152  0.000    321    191         3
     rdr Messidor2         B0_224 0.779   0.015  0.595 0.521  0.059          0.953           0.261 21.667    457   1287         3
     rdr Messidor2         B0_384 0.834   0.014  0.707 0.589  0.038          0.950           0.354 22.667    457   1287         3
     rdr Messidor2  B0_384_OUTRAS 0.814   0.029  0.666 0.557  0.012          0.952           0.292 22.000    457   1287         3
     rdr Messidor2       MNV3_224 0.715   0.014  0.520 0.453  0.031          0.941           0.203 27.000    457   1287         3
```

`f1` usa o limiar de maior F1 na validacao. `sensibilidade`, `especificidade` e `fn` usam o limiar
da validacao para sensibilidade 0.95. O F1 depende da proporcao de doentes:
compare entre bracos na mesma base, nunca entre bases.

## Candidato (AUC de validacao)

```
  tarefa          braco  auc_val  auc_val_dp candidato
     amd       MNV3_224    0.972       0.005          
     amd         B0_224    0.985       0.003          
     amd         B0_384    0.983       0.007       sim
     amd  B0_384_OUTRAS    0.988       0.001          
glaucoma       MNV3_224    0.853       0.001          
glaucoma         B0_224    0.870       0.015       sim
glaucoma B0_224_DISCO25    0.878       0.006          
glaucoma         B0_384    0.863       0.013          
glaucoma  B0_384_OUTRAS    0.883       0.012          
     rdr       MNV3_224    0.901       0.006          
     rdr         B0_224    0.928       0.007          
     rdr         B0_384    0.954       0.002       sim
     rdr  B0_384_OUTRAS    0.946       0.010          
```

## Comparacoes em AUC e F1

```
comparacao metrica   tarefa      base        braco_a  braco_b  media_a  media_b  diferenca  maior_desvio mesmo_sinal veredito  ic95_baixo  ic95_alto  sementes
        E1     auc      amd      ADAM         B0_224 MNV3_224    0.970    0.951      0.019         0.003         sim   efeito      -0.004      0.043         3
        E1      f1      amd      ADAM         B0_224 MNV3_224    0.828    0.744      0.084         0.034         sim   efeito       0.012      0.164         3
        E2     auc      amd      ADAM         B0_384   B0_224    0.970    0.970     -0.000         0.003         nao   empate      -0.014      0.013         3
        E2      f1      amd      ADAM         B0_384   B0_224    0.797    0.828     -0.031         0.036         nao   empate      -0.084      0.021         3
        E3     auc      amd      ADAM  B0_384_OUTRAS   B0_384    0.964    0.970     -0.006         0.006         sim   efeito      -0.012      0.006         3
        E3      f1      amd      ADAM  B0_384_OUTRAS   B0_384    0.833    0.797      0.036         0.036         nao   empate      -0.005      0.084         3
        E5     auc      amd      ADAM         B0_384 MNV3_224    0.970    0.951      0.019         0.003         sim   efeito      -0.003      0.040         3
        E5      f1      amd      ADAM         B0_384 MNV3_224    0.797    0.744      0.053         0.036         sim   efeito      -0.009      0.122         3
        E1     auc glaucoma     ORIGA         B0_224 MNV3_224    0.747    0.728      0.020         0.019         nao   empate      -0.020      0.051         3
        E1      f1 glaucoma     ORIGA         B0_224 MNV3_224    0.511    0.457      0.055         0.022         sim   efeito      -0.004      0.115         3
        E2     auc glaucoma     ORIGA         B0_384   B0_224    0.754    0.747      0.006         0.028         nao   empate      -0.006      0.033         3
        E2      f1 glaucoma     ORIGA         B0_384   B0_224    0.441    0.511     -0.071         0.050         sim   efeito      -0.115     -0.024         3
        E3     auc glaucoma     ORIGA  B0_384_OUTRAS   B0_384    0.728    0.754     -0.026         0.028         sim   empate      -0.053     -0.012         3
        E3      f1 glaucoma     ORIGA  B0_384_OUTRAS   B0_384    0.503    0.441      0.063         0.050         sim   efeito       0.026      0.104         3
        E4     auc glaucoma     ORIGA B0_224_DISCO25   B0_224    0.770    0.747      0.023         0.017         sim   efeito      -0.014      0.052         3
        E4      f1 glaucoma     ORIGA B0_224_DISCO25   B0_224    0.496    0.511     -0.015         0.022         nao   empate      -0.071      0.037         3
        E5     auc glaucoma     ORIGA         B0_224 MNV3_224    0.747    0.728      0.020         0.019         nao   empate      -0.020      0.051         3
        E5      f1 glaucoma     ORIGA         B0_224 MNV3_224    0.511    0.457      0.055         0.022         sim   efeito      -0.004      0.115         3
        E1     auc glaucoma    PAPILA         B0_224 MNV3_224    0.759    0.787     -0.028         0.036         nao   empate      -0.066      0.020         3
        E1      f1 glaucoma    PAPILA         B0_224 MNV3_224    0.502    0.493      0.009         0.114         nao   empate      -0.047      0.058         3
        E2     auc glaucoma    PAPILA         B0_384   B0_224    0.788    0.759      0.029         0.036         sim   empate      -0.014      0.062         3
        E2      f1 glaucoma    PAPILA         B0_384   B0_224    0.440    0.502     -0.062         0.053         sim   efeito      -0.108     -0.020         3
        E3     auc glaucoma    PAPILA  B0_384_OUTRAS   B0_384    0.783    0.788     -0.004         0.017         nao   empate      -0.023      0.020         3
        E3      f1 glaucoma    PAPILA  B0_384_OUTRAS   B0_384    0.465    0.440      0.026         0.043         nao   empate      -0.010      0.069         3
        E4     auc glaucoma    PAPILA B0_224_DISCO25   B0_224    0.799    0.759      0.040         0.036         sim   efeito      -0.024      0.112         3
        E4      f1 glaucoma    PAPILA B0_224_DISCO25   B0_224    0.458    0.502     -0.044         0.093         sim   empate      -0.107      0.020         3
        E5     auc glaucoma    PAPILA         B0_224 MNV3_224    0.759    0.787     -0.028         0.036         nao   empate      -0.066      0.020         3
        E5      f1 glaucoma    PAPILA         B0_224 MNV3_224    0.502    0.493      0.009         0.114         nao   empate      -0.047      0.058         3
        E1     auc glaucoma    REFUGE         B0_224 MNV3_224    0.796    0.768      0.028         0.032         sim   empate      -0.000      0.084         3
        E1      f1 glaucoma    REFUGE         B0_224 MNV3_224    0.476    0.325      0.151         0.063         sim   efeito       0.083      0.216         3
        E2     auc glaucoma    REFUGE         B0_384   B0_224    0.823    0.796      0.027         0.032         sim   empate      -0.010      0.058         3
        E2      f1 glaucoma    REFUGE         B0_384   B0_224    0.465    0.476     -0.011         0.093         nao   empate      -0.064      0.048         3
        E3     auc glaucoma    REFUGE  B0_384_OUTRAS   B0_384    0.809    0.823     -0.014         0.014         sim   empate      -0.054      0.002         3
        E3      f1 glaucoma    REFUGE  B0_384_OUTRAS   B0_384    0.395    0.465     -0.069         0.093         nao   empate      -0.123     -0.024         3
        E4     auc glaucoma    REFUGE B0_224_DISCO25   B0_224    0.887    0.796      0.092         0.032         sim   efeito       0.032      0.124         3
        E4      f1 glaucoma    REFUGE B0_224_DISCO25   B0_224    0.569    0.476      0.093         0.095         nao   empate       0.031      0.155         3
        E5     auc glaucoma    REFUGE         B0_224 MNV3_224    0.796    0.768      0.028         0.032         sim   empate      -0.000      0.084         3
        E5      f1 glaucoma    REFUGE         B0_224 MNV3_224    0.476    0.325      0.151         0.063         sim   efeito       0.083      0.216         3
        E1     auc      rdr     IDRiD         B0_224 MNV3_224    0.886    0.916     -0.029         0.031         sim   empate      -0.044     -0.004         3
        E1      f1      rdr     IDRiD         B0_224 MNV3_224    0.865    0.854      0.010         0.010         sim   empate      -0.002      0.024         3
        E2     auc      rdr     IDRiD         B0_384   B0_224    0.884    0.886     -0.003         0.043         nao   empate      -0.027      0.019         3
        E2      f1      rdr     IDRiD         B0_384   B0_224    0.862    0.865     -0.002         0.010         nao   empate      -0.016      0.012         3
        E3     auc      rdr     IDRiD  B0_384_OUTRAS   B0_384    0.899    0.884      0.016         0.043         nao   empate      -0.004      0.019         3
        E3      f1      rdr     IDRiD  B0_384_OUTRAS   B0_384    0.876    0.862      0.014         0.011         sim   efeito       0.007      0.022         3
        E5     auc      rdr     IDRiD         B0_384 MNV3_224    0.884    0.916     -0.032         0.043         sim   empate      -0.050     -0.003         3
        E5      f1      rdr     IDRiD         B0_384 MNV3_224    0.862    0.854      0.008         0.006         sim   efeito      -0.006      0.023         3
        E1     auc      rdr Messidor2         B0_224 MNV3_224    0.779    0.715      0.064         0.015         sim   efeito       0.047      0.087         3
        E1      f1      rdr Messidor2         B0_224 MNV3_224    0.521    0.453      0.069         0.059         sim   efeito       0.039      0.098         3
        E2     auc      rdr Messidor2         B0_384   B0_224    0.834    0.779      0.055         0.015         sim   efeito       0.041      0.072         3
        E2      f1      rdr Messidor2         B0_384   B0_224    0.589    0.521      0.068         0.059         nao   empate       0.046      0.092         3
        E3     auc      rdr Messidor2  B0_384_OUTRAS   B0_384    0.814    0.834     -0.020         0.029         nao   empate      -0.030     -0.013         3
        E3      f1      rdr Messidor2  B0_384_OUTRAS   B0_384    0.557    0.589     -0.033         0.038         sim   empate      -0.053     -0.013         3
        E5     auc      rdr Messidor2         B0_384 MNV3_224    0.834    0.715      0.119         0.014         sim   efeito       0.101      0.149         3
        E5      f1      rdr Messidor2         B0_384 MNV3_224    0.589    0.453      0.137         0.038         sim   efeito       0.103      0.173         3
```

## ADAM so nas fotos de maior resolucao

```
        braco   auc  imagens  doentes
       B0_224 0.961      153       47
       B0_384 0.964      153       47
B0_384_OUTRAS 0.960      153       47
     MNV3_224 0.928      153       47
```

## Bases e descarte

```
     base  rotuladas  faltando  incertos  usadas  positivos   tarefa
   REFUGE        800         0         0     800         80 glaucoma
    ORIGA        650         0         0     650        168 glaucoma
   PAPILA        420         0        68     420         87 glaucoma
    IDRiD        516         0         0     516        323      rdr
Messidor2       1744         0         4    1744        457      rdr
     ADAM       1200        52         0    1148        255      amd
```

```
  tarefa   base       motivo  fotos
     amd   ADAM   par_oposto      4
glaucoma PAPILA muito_escura     15
glaucoma REFUGE muito_escura      2
     rdr  IDRiD   par_oposto      4
```

## Epocas

0 de 81 treinos tiveram a melhor epoca nas 2 ultimas permitidas (30).
