# Auditoria do APTOS (P06)

Gerado por `src/retinopatia_aptos.py`.

- Fotos: 3662; com problema de leitura: 0.
- Copias exatas: 123 grupos, 251 fotos. Rotulo de doenca oposto: 6 grupos; so o grau diverge: 24.
- Pares quase identicos (hash visual) dentro do APTOS: 181.
- Entre o APTOS e IDRiD ou Messidor2: 0 copias exatas e 14 pares quase identicos.
- AUC do tamanho da foto (largura x altura) para separar os doentes: 0.821.

## Pares do mesmo olho com rotulos opostos

```
 base  corte  n_pares  discordantes  taxa  acaso  ic95_inf  ic95_sup             veredito
APTOS     20      250            36 0.144  0.482     0.106     0.193                     
APTOS     30      190            14 0.074  0.482     0.044     0.120 sem indicio de troca
APTOS     40      180            13 0.072  0.482     0.043     0.120                     
```

Veredito no corte de 30 pontos. Inclui as copias exatas. Nao achar contradicao
NAO prova que o rotulo esta certo.

## Doentes por tamanho de foto

```
 largura  altura  fotos  doentes  fracao_doentes
    1050    1050    974       54           0.055
    2416    1736    638      373           0.585
    2588    1958    533      258           0.484
    3216    2136    410      395           0.963
    2048    1536    351        0           0.000
     819     614    287        1           0.003
    3388    2588    141      128           0.908
    1504    1000     92       90           0.978
    1844    1226     61       48           0.787
    4288    2848     52       34           0.654
     640     480     42       42           1.000
    2896    1944     34       28           0.824
    2144    1424     28       27           0.964
    1476    1117     14        4           0.286
     474     358      2        2           1.000
    1467    1110      2        2           1.000
    2146    1764      1        1           1.000
```
