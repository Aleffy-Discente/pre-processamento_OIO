# Retinopatia com o APTOS (P06)

Exploratorio. Doente = grau 2 ou mais. Cada base e o teste uma vez; o limiar sai SO da validacao.
No APTOS, todas as tabelas usam so as fotos de 2416 x 1736 e 2588 x 1958 (tamanho e rotulo andam juntos nas outras),
exceto `aptos_por_tamanho.csv`.

## Criterio de leitura

Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. Diferenca = braco_a - braco_b.

| Leitura | A favor se | Entao | Senao |
|---|---|---|---|
| R1. com x sem APTOS (B0_384) | efeito no Messidor2 e nenhum efeito contra no IDRiD | faltavam fotos: usar o APTOS e avaliar a base DDR | nao misturar o APTOS; suspeitar do atalho |
| R2. B0_384_GRAUS x B0_384 | efeito em >= 2 das 3 bases | treinar com graus | manter duas classes |
| R3. B0_512 x B0_384 | efeito em >= 2 das 3 bases | propor 512 px e medir no Pi | manter 384 px |
| R4. B0_384 x MNV3_224, no APTOS | efeito e IC95% que nao inclua o zero | propor a B0 na retinopatia (D19) | manter a rede atual |

So a parte medida no APTOS e confirmacao: IDRiD e Messidor2 ja foram usados em estudos anteriores.

## Leitura (AUC)

```
leitura      braco_a          braco_b bases_a_favor bases_contra resposta                                                 acao
     R1       B0_384 B0_384_SEM_APTOS         IDRiD                   nao nao misturar o APTOS; suspeitar do atalho do tamanho
     R2 B0_384_GRAUS           B0_384                      IDRiD      nao                                  manter duas classes
     R3       B0_512           B0_384         APTOS                   nao                                        manter 384 px
     R4       B0_384         MNV3_224         APTOS               a favor                     propor a B0 na retinopatia (D19)
```

## Resultado no teste (media das sementes)

```
tarefa      base            braco   auc  auc_dp  auprc    f1  f1_dp  sensibilidade  especificidade      fn  n_pos  n_neg  sementes  auc_g2x0  espec_roc
   rdr     APTOS           B0_384 0.888   0.007  0.887 0.821  0.007          0.998           0.429   1.000    625    535         3     0.997      0.621
   rdr     APTOS     B0_384_GRAUS 0.871   0.023  0.855 0.832  0.004          0.999           0.450   0.667    625    535         3     0.998      0.627
   rdr     APTOS           B0_512 0.904   0.007  0.900 0.823  0.004          0.998           0.431   1.333    625    535         3     0.998      0.681
   rdr     APTOS         MNV3_224 0.857   0.004  0.859 0.802  0.008          0.989           0.336   7.000    625    535         3     0.972      0.526
   rdr     IDRiD           B0_384 0.967   0.001  0.983 0.918  0.007          0.909           0.901  29.333    321    191         3     0.942      0.757
   rdr     IDRiD     B0_384_GRAUS 0.952   0.003  0.974 0.898  0.005          0.954           0.688  14.667    321    191         3     0.916      0.709
   rdr     IDRiD B0_384_SEM_APTOS 0.884   0.043  0.913 0.862  0.006          0.995           0.370   1.667    321    191         3     0.874      0.606
   rdr     IDRiD           B0_512 0.961   0.006  0.979 0.911  0.008          0.938           0.810  20.000    321    191         3     0.936      0.784
   rdr     IDRiD         MNV3_224 0.941   0.006  0.968 0.891  0.004          0.948           0.616  16.667    321    191         3     0.900      0.627
   rdr Messidor2           B0_384 0.846   0.019  0.746 0.554  0.092          0.458           0.965 247.667    457   1287         3     0.801      0.309
   rdr Messidor2     B0_384_GRAUS 0.861   0.018  0.772 0.523  0.076          0.391           0.983 278.333    457   1287         3     0.819      0.327
   rdr Messidor2 B0_384_SEM_APTOS 0.834   0.014  0.707 0.589  0.038          0.950           0.354  22.667    457   1287         3     0.799      0.371
   rdr Messidor2           B0_512 0.864   0.010  0.765 0.599  0.105          0.481           0.964 237.000    457   1287         3     0.830      0.351
   rdr Messidor2         MNV3_224 0.733   0.013  0.555 0.413  0.039          0.315           0.947 313.000    457   1287         3     0.671      0.158
```

`f1` usa o limiar de maior F1 na validacao; `sensibilidade`, `especificidade` e `fn`, o limiar da
validacao para sensibilidade 0.95. `auc_g2x0`: grau 2 contra grau 0. `espec_roc`: especificidade
com sensibilidade 0.95 no limiar do proprio teste; so descritiva.

## Comparacoes

```
leitura        metrica      base      braco_a          braco_b  media_a  media_b  diferenca  maior_desvio mesmo_sinal veredito  ic95_baixo  ic95_alto  sementes
     R2            auc     APTOS B0_384_GRAUS           B0_384    0.871    0.888     -0.017         0.023         nao   empate      -0.018      0.004         3
     R2       auc_g2x0     APTOS B0_384_GRAUS           B0_384    0.998    0.997      0.001         0.001         nao   empate      -0.000      0.003         3
     R2             f1     APTOS B0_384_GRAUS           B0_384    0.832    0.821      0.011         0.007         sim   efeito       0.003      0.018         3
     R2 especificidade     APTOS B0_384_GRAUS           B0_384    0.450    0.429      0.021         0.012         sim   efeito       0.009      0.033         3
     R3            auc     APTOS       B0_512           B0_384    0.904    0.888      0.016         0.007         sim   efeito       0.010      0.031         3
     R3       auc_g2x0     APTOS       B0_512           B0_384    0.998    0.997      0.001         0.001         sim   efeito      -0.000      0.002         3
     R3             f1     APTOS       B0_512           B0_384    0.823    0.821      0.002         0.007         nao   empate      -0.004      0.008         3
     R3 especificidade     APTOS       B0_512           B0_384    0.431    0.429      0.002         0.037         nao   empate      -0.014      0.017         3
     R4            auc     APTOS       B0_384         MNV3_224    0.888    0.857      0.031         0.007         sim   efeito       0.011      0.049         3
     R4       auc_g2x0     APTOS       B0_384         MNV3_224    0.997    0.972      0.025         0.001         sim   efeito       0.012      0.032         3
     R4             f1     APTOS       B0_384         MNV3_224    0.821    0.802      0.019         0.008         sim   efeito       0.007      0.032         3
     R4 especificidade     APTOS       B0_384         MNV3_224    0.429    0.336      0.093         0.075         sim   efeito       0.067      0.122         3
     R1            auc     IDRiD       B0_384 B0_384_SEM_APTOS    0.967    0.884      0.083         0.043         sim   efeito       0.048      0.094         3
     R1       auc_g2x0     IDRiD       B0_384 B0_384_SEM_APTOS    0.942    0.874      0.068         0.021         sim   efeito       0.037      0.092         3
     R1             f1     IDRiD       B0_384 B0_384_SEM_APTOS    0.918    0.862      0.055         0.007         sim   efeito       0.032      0.079         3
     R1 especificidade     IDRiD       B0_384 B0_384_SEM_APTOS    0.901    0.370      0.531         0.096         sim   efeito       0.471      0.586         3
     R2            auc     IDRiD B0_384_GRAUS           B0_384    0.952    0.967     -0.015         0.003         sim   efeito      -0.023     -0.006         3
     R2       auc_g2x0     IDRiD B0_384_GRAUS           B0_384    0.916    0.942     -0.026         0.007         sim   efeito      -0.041     -0.012         3
     R2             f1     IDRiD B0_384_GRAUS           B0_384    0.898    0.918     -0.020         0.007         sim   efeito      -0.035     -0.003         3
     R2 especificidade     IDRiD B0_384_GRAUS           B0_384    0.688    0.901     -0.213         0.064         sim   efeito      -0.262     -0.168         3
     R3            auc     IDRiD       B0_512           B0_384    0.961    0.967     -0.005         0.006         nao   empate      -0.012      0.002         3
     R3       auc_g2x0     IDRiD       B0_512           B0_384    0.936    0.942     -0.006         0.012         nao   empate      -0.020      0.005         3
     R3             f1     IDRiD       B0_512           B0_384    0.911    0.918     -0.007         0.008         nao   empate      -0.024      0.009         3
     R3 especificidade     IDRiD       B0_512           B0_384    0.810    0.901     -0.091         0.065         sim   efeito      -0.131     -0.051         3
     R4            auc     IDRiD       B0_384         MNV3_224    0.967    0.941      0.026         0.006         sim   efeito       0.013      0.037         3
     R4       auc_g2x0     IDRiD       B0_384         MNV3_224    0.942    0.900      0.042         0.012         sim   efeito       0.021      0.062         3
     R4             f1     IDRiD       B0_384         MNV3_224    0.918    0.891      0.026         0.007         sim   efeito       0.007      0.046         3
     R4 especificidade     IDRiD       B0_384         MNV3_224    0.901    0.616      0.284         0.064         sim   efeito       0.227      0.346         3
     R1            auc Messidor2       B0_384 B0_384_SEM_APTOS    0.846    0.834      0.012         0.019         nao   empate      -0.007      0.029         3
     R1       auc_g2x0 Messidor2       B0_384 B0_384_SEM_APTOS    0.801    0.799      0.002         0.029         nao   empate      -0.018      0.028         3
     R1             f1 Messidor2       B0_384 B0_384_SEM_APTOS    0.554    0.589     -0.035         0.092         nao   empate      -0.068     -0.005         3
     R1 especificidade Messidor2       B0_384 B0_384_SEM_APTOS    0.965    0.354      0.611         0.066         sim   efeito       0.582      0.642         3
     R2            auc Messidor2 B0_384_GRAUS           B0_384    0.861    0.846      0.015         0.019         nao   empate      -0.005      0.016         3
     R2       auc_g2x0 Messidor2 B0_384_GRAUS           B0_384    0.819    0.801      0.018         0.029         nao   empate      -0.009      0.019         3
     R2             f1 Messidor2 B0_384_GRAUS           B0_384    0.523    0.554     -0.031         0.092         nao   empate      -0.052     -0.012         3
     R2 especificidade Messidor2 B0_384_GRAUS           B0_384    0.983    0.965      0.018         0.018         sim   efeito       0.011      0.024         3
     R3            auc Messidor2       B0_512           B0_384    0.864    0.846      0.018         0.019         sim   empate       0.007      0.029         3
     R3       auc_g2x0 Messidor2       B0_512           B0_384    0.830    0.801      0.029         0.029         sim   efeito       0.015      0.045         3
     R3             f1 Messidor2       B0_512           B0_384    0.599    0.554      0.045         0.105         sim   empate       0.027      0.062         3
     R3 especificidade Messidor2       B0_512           B0_384    0.964    0.965     -0.002         0.019         nao   empate      -0.007      0.005         3
     R4            auc Messidor2       B0_384         MNV3_224    0.846    0.733      0.113         0.019         sim   efeito       0.084      0.128         3
     R4       auc_g2x0 Messidor2       B0_384         MNV3_224    0.801    0.671      0.130         0.029         sim   efeito       0.095      0.149         3
     R4             f1 Messidor2       B0_384         MNV3_224    0.554    0.413      0.142         0.092         sim   efeito       0.110      0.172         3
     R4 especificidade Messidor2       B0_384         MNV3_224    0.965    0.947      0.018         0.017         sim   efeito       0.010      0.026         3
```

## Por grau

```
     base            braco  grau  fotos  auc_vs_g0  marcadas      fn
    APTOS           B0_384     0    262        NaN    37.667     NaN
    APTOS           B0_384     1    273      0.984   267.667     NaN
    APTOS           B0_384     2    393      0.997   392.000   1.000
    APTOS           B0_384     3    107      0.999   107.000   0.000
    APTOS           B0_384     4    125      0.998   125.000   0.000
    APTOS     B0_384_GRAUS     0    262        NaN    28.333     NaN
    APTOS     B0_384_GRAUS     1    273      0.986   266.000     NaN
    APTOS     B0_384_GRAUS     2    393      0.998   392.667   0.333
    APTOS     B0_384_GRAUS     3    107      1.000   107.000   0.000
    APTOS     B0_384_GRAUS     4    125      0.998   124.667   0.333
    APTOS           B0_512     0    262        NaN    38.333     NaN
    APTOS           B0_512     1    273      0.983   266.000     NaN
    APTOS           B0_512     2    393      0.998   392.000   1.000
    APTOS           B0_512     3    107      1.000   107.000   0.000
    APTOS           B0_512     4    125      0.999   124.667   0.333
    APTOS         MNV3_224     0    262        NaN    94.333     NaN
    APTOS         MNV3_224     1    273      0.925   260.667     NaN
    APTOS         MNV3_224     2    393      0.972   388.333   4.667
    APTOS         MNV3_224     3    107      0.984   106.000   1.000
    APTOS         MNV3_224     4    125      0.977   123.667   1.333
    IDRiD           B0_384     0    167        NaN    16.333     NaN
    IDRiD           B0_384     1     24      0.618     2.667     NaN
    IDRiD           B0_384     2    167      0.942   140.333  26.667
    IDRiD           B0_384     3     92      0.996    91.333   0.667
    IDRiD           B0_384     4     62      0.993    60.000   2.000
    IDRiD     B0_384_GRAUS     0    167        NaN    50.667     NaN
    IDRiD     B0_384_GRAUS     1     24      0.574     9.000     NaN
    IDRiD     B0_384_GRAUS     2    167      0.916   152.667  14.333
    IDRiD     B0_384_GRAUS     3     92      0.993    91.667   0.333
    IDRiD     B0_384_GRAUS     4     62      0.992    62.000   0.000
    IDRiD B0_384_SEM_APTOS     0    167        NaN   103.000     NaN
    IDRiD B0_384_SEM_APTOS     1     24      0.583    17.333     NaN
    IDRiD B0_384_SEM_APTOS     2    167      0.874   165.333   1.667
    IDRiD B0_384_SEM_APTOS     3     92      0.919    92.000   0.000
    IDRiD B0_384_SEM_APTOS     4     62      0.881    62.000   0.000
    IDRiD           B0_512     0    167        NaN    28.667     NaN
    IDRiD           B0_512     1     24      0.615     7.667     NaN
    IDRiD           B0_512     2    167      0.936   147.333  19.667
    IDRiD           B0_512     3     92      0.994    91.667   0.333
    IDRiD           B0_512     4     62      0.991    62.000   0.000
    IDRiD         MNV3_224     0    167        NaN    63.667     NaN
    IDRiD         MNV3_224     1     24      0.536     9.667     NaN
    IDRiD         MNV3_224     2    167      0.900   150.667  16.333
    IDRiD         MNV3_224     3     92      0.983    91.667   0.333
    IDRiD         MNV3_224     4     62      0.988    62.000   0.000
Messidor2           B0_384     0   1017        NaN    36.333     NaN
Messidor2           B0_384     1    270      0.512     8.333     NaN
Messidor2           B0_384     2    347      0.801   110.000 237.000
Messidor2           B0_384     3     75      0.988    69.000   6.000
Messidor2           B0_384     4     35      0.985    30.333   4.667
Messidor2     B0_384_GRAUS     0   1017        NaN    18.000     NaN
Messidor2     B0_384_GRAUS     1    270      0.513     4.000     NaN
Messidor2     B0_384_GRAUS     2    347      0.819    78.333 268.667
Messidor2     B0_384_GRAUS     3     75      0.993    69.000   6.000
Messidor2     B0_384_GRAUS     4     35      0.994    31.333   3.667
Messidor2 B0_384_SEM_APTOS     0   1017        NaN   635.000     NaN
Messidor2 B0_384_SEM_APTOS     1    270      0.562   196.667     NaN
Messidor2 B0_384_SEM_APTOS     2    347      0.799   325.000  22.000
Messidor2 B0_384_SEM_APTOS     3     75      0.970    74.333   0.667
Messidor2 B0_384_SEM_APTOS     4     35      0.964    35.000   0.000
Messidor2           B0_512     0   1017        NaN    35.667     NaN
Messidor2           B0_512     1    270      0.558    11.000     NaN
Messidor2           B0_512     2    347      0.830   121.000 226.000
Messidor2           B0_512     3     75      0.989    68.667   6.333
Messidor2           B0_512     4     35      0.982    30.333   4.667
Messidor2         MNV3_224     0   1017        NaN    57.000     NaN
Messidor2         MNV3_224     1    270      0.518    11.000     NaN
Messidor2         MNV3_224     2    347      0.671    61.333 285.667
Messidor2         MNV3_224     3     75      0.924    56.000  19.000
Messidor2         MNV3_224     4     35      0.940    26.667   8.333
```

## APTOS por tamanho de foto (descritivo)

```
   tamanho        braco  fotos  doentes   auc
     todas       B0_384   3649     1480 0.962
     todas B0_384_GRAUS   3649     1480 0.958
     todas       B0_512   3649     1480 0.965
     todas     MNV3_224   3649     1480 0.905
principais       B0_384   1160      625 0.888
principais B0_384_GRAUS   1160      625 0.871
principais       B0_512   1160      625 0.904
principais     MNV3_224   1160      625 0.857
```

Cada tamanho em separado: `aptos_por_tamanho.csv`.

## AUC de validacao por base

```
    teste            braco base_validacao  fotos  doentes   auc
    APTOS           B0_384          IDRiD    100       62 0.954
    APTOS           B0_384      Messidor2    372       85 0.962
    APTOS     B0_384_GRAUS          IDRiD    100       62 0.948
    APTOS     B0_384_GRAUS      Messidor2    372       85 0.969
    APTOS           B0_512          IDRiD    100       62 0.969
    APTOS           B0_512      Messidor2    372       85 0.971
    APTOS         MNV3_224          IDRiD    100       62 0.928
    APTOS         MNV3_224      Messidor2    372       85 0.886
    IDRiD           B0_384          APTOS    732      299 0.981
    IDRiD           B0_384      Messidor2    375       87 0.962
    IDRiD     B0_384_GRAUS          APTOS    732      299 0.979
    IDRiD     B0_384_GRAUS      Messidor2    375       87 0.956
    IDRiD B0_384_SEM_APTOS      Messidor2    375       87 0.968
    IDRiD           B0_512          APTOS    732      299 0.982
    IDRiD           B0_512      Messidor2    375       87 0.967
    IDRiD         MNV3_224          APTOS    732      299 0.978
    IDRiD         MNV3_224      Messidor2    375       87 0.886
Messidor2           B0_384          APTOS    732      299 0.981
Messidor2           B0_384          IDRiD    100       62 0.938
Messidor2     B0_384_GRAUS          APTOS    732      299 0.979
Messidor2     B0_384_GRAUS          IDRiD    100       62 0.936
Messidor2 B0_384_SEM_APTOS          IDRiD    100       62 0.941
Messidor2           B0_512          APTOS    732      299 0.982
Messidor2           B0_512          IDRiD    100       62 0.953
Messidor2         MNV3_224          APTOS    732      299 0.978
Messidor2         MNV3_224          IDRiD    100       62 0.892
```

Nao escolher braco pela validacao do APTOS: ela pode premiar o atalho do tamanho.

## Bases e descarte

```
     base  rotuladas  faltando  incertos  usadas  positivos tarefa
    IDRiD        516         0         0     516        323    rdr
Messidor2       1744         0         4    1744        457    rdr
    APTOS       3662         0         0    3662       1487    rdr
```

```
 base       motivo  fotos
APTOS copia_oposta     13
IDRiD   par_oposto      4
```

Fotos fora das saidas de grau (copias com graus diferentes): 49.
O APTOS nao informa o paciente: os dois olhos podem cair em partes diferentes.

## Epocas

0 de 42 treinos tiveram a melhor epoca nas 2 ultimas permitidas (30).
