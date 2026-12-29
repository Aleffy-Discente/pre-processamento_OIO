# Glaucoma com o LAG, recorte do disco e duas entradas (P05)

Cada base e o teste uma vez. O LAG so e testado com modelos treinados sem ele. Limiar e melhor braco
saem SO da validacao. `_COM_LAG` = o LAG tambem estava no treino e na validacao. `DUAS` = media, em
logito, das notas de `INTEIRA` e `DISCO25` da mesma semente.

## Criterio de leitura

Efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o mesmo
sinal nas tres sementes. Senao, e empate. No LAG exige-se tambem IC95% que nao inclua o zero.
Diferenca = braco_a - braco_b.

| Leitura | A favor se | Entao | Senao |
|---|---|---|---|
| G1. DISCO25 com x sem LAG no treino | efeito em >= 2 das 3 bases antigas | faltavam doentes: usar o LAG e buscar o AIROGS | o limite nao e so quantidade |
| G2. DISCO25 x INTEIRA, no LAG | efeito | propor o recorte de 2,5 DD como base do glaucoma (revisar D12) | manter a HYBRID sem recorte (D12) |
| G3. DUAS x DISCO25, no LAG | efeito | propor duas passagens e medir no Pi | ficar com uma passagem |
| G4. especificidade com 95% de sensibilidade (ROC do teste, so descritiva), no melhor braco pela validacao | >= 0,50 em >= 3 das 4 bases | tratar do limiar | ainda falta separar melhor doentes e saudaveis |

G2 e G3 sao a confirmacao: o LAG e olhado uma vez. G1 e exploratoria: as tres bases antigas ja foram usadas.
`G1_apoio` repete G1 com a foto inteira e nao entra na leitura.

## Leitura (AUC)

```
leitura                                                             bracos                   bases bases_a_favor resposta                                           acao
     G1                                          DISCO25_COM_LAG x DISCO25     REFUGE ORIGA PAPILA        REFUGE      nao o limite nao e so quantidade; ver Q12 do plano
     G2                                                  DISCO25 x INTEIRA                     LAG                    nao              manter a HYBRID sem recorte (D12)
     G3                                                     DUAS x DISCO25                     LAG           LAG  a favor            propor duas passagens e medir no Pi
     G4 LAG: DUAS; ORIGA: DUAS; PAPILA: DUAS_COM_LAG; REFUGE: DUAS_COM_LAG REFUGE ORIGA PAPILA LAG    LAG REFUGE      nao ainda falta separar melhor doentes e saudaveis
```

## Resultado no teste (media das sementes)

```
  tarefa   base           braco   auc  auc_dp  auprc    f1  f1_dp  sensibilidade  especificidade     fn  n_pos  n_neg  sementes
glaucoma    LAG         DISCO25 0.885   0.009  0.844 0.745  0.012          0.949           0.433 86.333   1708   3142         3
glaucoma    LAG            DUAS 0.904   0.006  0.867 0.739  0.020          0.951           0.504 84.000   1708   3142         3
glaucoma    LAG         INTEIRA 0.885   0.007  0.833 0.645  0.058          0.980           0.282 34.000   1708   3142         3
glaucoma  ORIGA         DISCO25 0.770   0.003  0.536 0.496  0.016          0.966           0.252  5.667    168    482         3
glaucoma  ORIGA DISCO25_COM_LAG 0.756   0.021  0.543 0.493  0.011          0.952           0.294  8.000    168    482         3
glaucoma  ORIGA            DUAS 0.783   0.009  0.556 0.556  0.022          0.968           0.195  5.333    168    482         3
glaucoma  ORIGA    DUAS_COM_LAG 0.800   0.007  0.596 0.576  0.018          0.806           0.634 32.667    168    482         3
glaucoma  ORIGA         INTEIRA 0.747   0.017  0.523 0.511  0.022          0.994           0.038  1.000    168    482         3
glaucoma  ORIGA INTEIRA_COM_LAG 0.783   0.006  0.592 0.528  0.069          0.621           0.761 63.667    168    482         3
glaucoma PAPILA         DISCO25 0.799   0.007  0.578 0.458  0.093          0.960           0.229  3.333     83    322         3
glaucoma PAPILA DISCO25_COM_LAG 0.687   0.037  0.454 0.392  0.016          0.964           0.101  3.000     83    322         3
glaucoma PAPILA            DUAS 0.805   0.012  0.593 0.501  0.032          0.988           0.083  1.000     83    322         3
glaucoma PAPILA    DUAS_COM_LAG 0.771   0.018  0.576 0.466  0.017          0.892           0.389  9.000     83    322         3
glaucoma PAPILA         INTEIRA 0.759   0.036  0.524 0.502  0.053          0.988           0.037  1.000     83    322         3
glaucoma PAPILA INTEIRA_COM_LAG 0.792   0.006  0.597 0.505  0.022          0.827           0.539 14.333     83    322         3
glaucoma REFUGE         DISCO25 0.887   0.007  0.641 0.569  0.095          0.979           0.211  1.667     79    719         3
glaucoma REFUGE DISCO25_COM_LAG 0.936   0.015  0.762 0.587  0.084          0.928           0.713  5.667     79    719         3
glaucoma REFUGE            DUAS 0.874   0.020  0.632 0.576  0.072          0.966           0.216  2.667     79    719         3
glaucoma REFUGE    DUAS_COM_LAG 0.940   0.011  0.827 0.751  0.007          0.810           0.930 15.000     79    719         3
glaucoma REFUGE         INTEIRA 0.796   0.032  0.473 0.476  0.060          0.932           0.175  5.333     79    719         3
glaucoma REFUGE INTEIRA_COM_LAG 0.899   0.019  0.764 0.721  0.035          0.747           0.933 20.000     79    719         3
```

`f1` usa o limiar de maior F1 na validacao; `sensibilidade`, `especificidade` e `fn`, o limiar da
validacao para sensibilidade 0.95.

## Comparacoes em AUC e F1

```
 leitura metrica   base         braco_a braco_b  media_a  media_b  diferenca  maior_desvio mesmo_sinal veredito  ic95_baixo  ic95_alto  sementes
      G2     auc    LAG         DISCO25 INTEIRA    0.885    0.885     -0.000         0.009         nao   empate      -0.014      0.003         3
      G2      f1    LAG         DISCO25 INTEIRA    0.745    0.645      0.100         0.058         sim   efeito       0.085      0.119         3
      G3     auc    LAG            DUAS DISCO25    0.904    0.885      0.019         0.009         sim   efeito       0.013      0.019         3
      G3      f1    LAG            DUAS DISCO25    0.739    0.745     -0.007         0.020         sim   empate      -0.016      0.002         3
      G1     auc  ORIGA DISCO25_COM_LAG DISCO25    0.756    0.770     -0.015         0.021         nao   empate      -0.055      0.020         3
      G1      f1  ORIGA DISCO25_COM_LAG DISCO25    0.493    0.496     -0.003         0.016         nao   empate      -0.049      0.043         3
G1_apoio     auc  ORIGA INTEIRA_COM_LAG INTEIRA    0.783    0.747      0.036         0.017         sim   efeito       0.000      0.061         3
G1_apoio      f1  ORIGA INTEIRA_COM_LAG INTEIRA    0.528    0.511      0.017         0.069         nao   empate      -0.030      0.064         3
      G2     auc  ORIGA         DISCO25 INTEIRA    0.770    0.747      0.023         0.017         sim   efeito      -0.014      0.052         3
      G2      f1  ORIGA         DISCO25 INTEIRA    0.496    0.511     -0.015         0.022         nao   empate      -0.071      0.037         3
      G3     auc  ORIGA            DUAS DISCO25    0.783    0.770      0.013         0.009         sim   efeito      -0.004      0.030         3
      G3      f1  ORIGA            DUAS DISCO25    0.556    0.496      0.060         0.022         sim   efeito       0.023      0.101         3
      G1     auc PAPILA DISCO25_COM_LAG DISCO25    0.687    0.799     -0.113         0.037         sim   efeito      -0.208     -0.048         3
      G1      f1 PAPILA DISCO25_COM_LAG DISCO25    0.392    0.458     -0.066         0.093         nao   empate      -0.148      0.013         3
G1_apoio     auc PAPILA INTEIRA_COM_LAG INTEIRA    0.792    0.759      0.033         0.036         nao   empate      -0.024      0.087         3
G1_apoio      f1 PAPILA INTEIRA_COM_LAG INTEIRA    0.505    0.502      0.003         0.053         nao   empate      -0.063      0.067         3
      G2     auc PAPILA         DISCO25 INTEIRA    0.799    0.759      0.040         0.036         sim   efeito      -0.024      0.112         3
      G2      f1 PAPILA         DISCO25 INTEIRA    0.458    0.502     -0.044         0.093         sim   empate      -0.107      0.020         3
      G3     auc PAPILA            DUAS DISCO25    0.805    0.799      0.006         0.012         sim   empate      -0.022      0.026         3
      G3      f1 PAPILA            DUAS DISCO25    0.501    0.458      0.043         0.093         nao   empate      -0.001      0.084         3
      G1     auc REFUGE DISCO25_COM_LAG DISCO25    0.936    0.887      0.048         0.015         sim   efeito       0.014      0.081         3
      G1      f1 REFUGE DISCO25_COM_LAG DISCO25    0.587    0.569      0.018         0.095         nao   empate      -0.036      0.069         3
G1_apoio     auc REFUGE INTEIRA_COM_LAG INTEIRA    0.899    0.796      0.103         0.032         sim   efeito       0.052      0.134         3
G1_apoio      f1 REFUGE INTEIRA_COM_LAG INTEIRA    0.721    0.476      0.245         0.060         sim   efeito       0.185      0.305         3
      G2     auc REFUGE         DISCO25 INTEIRA    0.887    0.796      0.092         0.032         sim   efeito       0.032      0.124         3
      G2      f1 REFUGE         DISCO25 INTEIRA    0.569    0.476      0.093         0.095         nao   empate       0.031      0.155         3
      G3     auc REFUGE            DUAS DISCO25    0.874    0.887     -0.013         0.020         nao   empate      -0.031      0.009         3
      G3      f1 REFUGE            DUAS DISCO25    0.576    0.569      0.007         0.095         nao   empate      -0.028      0.043         3
```

A leitura usa G1 nas bases antigas e G2 e G3 no LAG; as outras linhas sao so contexto.

## Meta de especificidade (G4)

```
  base           braco  espec_roc  especificidade  sensibilidade     fn    f1  n_pos  sementes  auc_val_comum melhor_na_validacao atingiu
   LAG         DISCO25      0.433           0.433          0.949 86.333 0.745   1708         3          0.885                         nao
   LAG            DUAS      0.524           0.504          0.951 84.000 0.739   1708         3          0.898                 sim     sim
   LAG         INTEIRA      0.475           0.282          0.980 34.000 0.645   1708         3          0.877                         nao
 ORIGA         DISCO25      0.333           0.252          0.966  5.667 0.496    168         3          0.923                         nao
 ORIGA DISCO25_COM_LAG      0.336           0.294          0.952  8.000 0.493    168         3          0.910                         nao
 ORIGA            DUAS      0.290           0.195          0.968  5.333 0.556    168         3          0.927                 sim     nao
 ORIGA    DUAS_COM_LAG      0.288           0.634          0.806 32.667 0.576    168         3          0.924                         nao
 ORIGA         INTEIRA      0.188           0.038          0.994  1.000 0.511    168         3          0.889                         nao
 ORIGA INTEIRA_COM_LAG      0.259           0.761          0.621 63.667 0.528    168         3          0.909                         nao
PAPILA         DISCO25      0.283           0.229          0.960  3.333 0.458     83         3          0.890                         nao
PAPILA DISCO25_COM_LAG      0.164           0.101          0.964  3.000 0.392     83         3          0.899                         nao
PAPILA            DUAS      0.345           0.083          0.988  1.000 0.501     83         3          0.903                         nao
PAPILA    DUAS_COM_LAG      0.231           0.389          0.892  9.000 0.466     83         3          0.906                 sim     nao
PAPILA         INTEIRA      0.238           0.037          0.988  1.000 0.502     83         3          0.878                         nao
PAPILA INTEIRA_COM_LAG      0.223           0.539          0.827 14.333 0.505     83         3          0.888                         nao
REFUGE         DISCO25      0.389           0.211          0.979  1.667 0.569     79         3          0.820                         nao
REFUGE DISCO25_COM_LAG      0.585           0.713          0.928  5.667 0.587     79         3          0.848                         sim
REFUGE            DUAS      0.300           0.216          0.966  2.667 0.576     79         3          0.849                         nao
REFUGE    DUAS_COM_LAG      0.614           0.930          0.810 15.000 0.751     79         3          0.868                 sim     sim
REFUGE         INTEIRA      0.122           0.175          0.932  5.333 0.476     79         3          0.842                         nao
REFUGE INTEIRA_COM_LAG      0.337           0.933          0.747 20.000 0.721     79         3          0.852                         nao
```

`espec_roc` = especificidade com sensibilidade 0.95 na ROC do proprio teste: so
descritiva. `auc_val_comum` = AUC de validacao nas fotos das bases antigas, iguais em todos os bracos;
ela escolhe o melhor braco de cada base de teste.

## AUC de validacao por base

```
 teste           braco base_validacao  fotos  doentes   auc
   LAG         DISCO25          ORIGA    130       34 0.816
   LAG         DISCO25         PAPILA     82       17 0.876
   LAG         DISCO25         REFUGE    157       16 0.935
   LAG            DUAS          ORIGA    130       34 0.821
   LAG            DUAS         PAPILA     82       17 0.887
   LAG            DUAS         REFUGE    157       16 0.948
   LAG         INTEIRA          ORIGA    130       34 0.801
   LAG         INTEIRA         PAPILA     82       17 0.871
   LAG         INTEIRA         REFUGE    157       16 0.913
 ORIGA         DISCO25         PAPILA     82       17 0.858
 ORIGA         DISCO25         REFUGE    157       16 0.955
 ORIGA DISCO25_COM_LAG            LAG    965      339 0.980
 ORIGA DISCO25_COM_LAG         PAPILA     82       17 0.851
 ORIGA DISCO25_COM_LAG         REFUGE    157       16 0.942
 ORIGA            DUAS         PAPILA     82       17 0.874
 ORIGA            DUAS         REFUGE    157       16 0.960
 ORIGA    DUAS_COM_LAG            LAG    965      339 0.995
 ORIGA    DUAS_COM_LAG         PAPILA     82       17 0.915
 ORIGA    DUAS_COM_LAG         REFUGE    157       16 0.925
 ORIGA         INTEIRA         PAPILA     82       17 0.865
 ORIGA         INTEIRA         REFUGE    157       16 0.903
 ORIGA INTEIRA_COM_LAG            LAG    965      339 0.994
 ORIGA INTEIRA_COM_LAG         PAPILA     82       17 0.940
 ORIGA INTEIRA_COM_LAG         REFUGE    157       16 0.870
PAPILA         DISCO25          ORIGA    130       34 0.823
PAPILA         DISCO25         REFUGE    157       16 0.937
PAPILA DISCO25_COM_LAG            LAG    965      339 0.983
PAPILA DISCO25_COM_LAG          ORIGA    130       34 0.830
PAPILA DISCO25_COM_LAG         REFUGE    157       16 0.931
PAPILA            DUAS          ORIGA    130       34 0.831
PAPILA            DUAS         REFUGE    157       16 0.956
PAPILA    DUAS_COM_LAG            LAG    965      339 0.996
PAPILA    DUAS_COM_LAG          ORIGA    130       34 0.849
PAPILA    DUAS_COM_LAG         REFUGE    157       16 0.934
PAPILA         INTEIRA          ORIGA    130       34 0.794
PAPILA         INTEIRA         REFUGE    157       16 0.925
PAPILA INTEIRA_COM_LAG            LAG    965      339 0.995
PAPILA INTEIRA_COM_LAG          ORIGA    130       34 0.826
PAPILA INTEIRA_COM_LAG         REFUGE    157       16 0.899
REFUGE         DISCO25          ORIGA    130       34 0.785
REFUGE         DISCO25         PAPILA     82       17 0.850
REFUGE DISCO25_COM_LAG            LAG    965      339 0.983
REFUGE DISCO25_COM_LAG          ORIGA    130       34 0.843
REFUGE DISCO25_COM_LAG         PAPILA     82       17 0.857
REFUGE            DUAS          ORIGA    130       34 0.817
REFUGE            DUAS         PAPILA     82       17 0.881
REFUGE    DUAS_COM_LAG            LAG    965      339 0.996
REFUGE    DUAS_COM_LAG          ORIGA    130       34 0.850
REFUGE    DUAS_COM_LAG         PAPILA     82       17 0.890
REFUGE         INTEIRA          ORIGA    130       34 0.803
REFUGE         INTEIRA         PAPILA     82       17 0.890
REFUGE INTEIRA_COM_LAG            LAG    965      339 0.996
REFUGE INTEIRA_COM_LAG          ORIGA    130       34 0.825
REFUGE INTEIRA_COM_LAG         PAPILA     82       17 0.887
```

Com o LAG no treino, ele responde pela maior parte da validacao e do limiar.

## Escala do disco no LAG

Marcadas: 60 de 60; sem disco visivel: 0; aceitas sem corrigir o circulo: 3.
fov_degrees das fotos de ajuste: 28.5 (no config: 28.5).
Conferencia em 30 fotos: erro absoluto mediano do diametro 14.1% (limite 15%); centro a mais de 0.5 diametro em 0.0% (limite 10%).
Aprovada.

## Bases e descarte

```
  base  rotuladas  faltando  incertos  usadas  positivos   tarefa
REFUGE        800         0         0     800         80 glaucoma
 ORIGA        650         0         0     650        168 glaucoma
PAPILA        420         0        68     420         87 glaucoma
   LAG       4854         0         0    4854       1711 glaucoma
```

```
  base       motivo  fotos
   LAG muito_escura      4
PAPILA muito_escura     15
REFUGE muito_escura      2
```

## Limitacoes

- O LAG nao informa paciente nem olho: os dois olhos podem cair em partes diferentes.
- A foto inteira do LAG mostra menos retina que a das outras bases, o que pode favorecer o recorte em G2.
- O rotulo do LAG usa pressao do olho e campo visual, que a foto nao mostra.

## Epocas

0 de 42 treinos tiveram a melhor epoca nas 2 ultimas permitidas (30).
