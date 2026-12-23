# Glaucoma: teto do disco optico (P03)

Exploratorio: as tres bases ja foram vistas no v1 e no P01. Limiar escolhido SO na validacao.

**`MARCADO_*` e teto, nao politica implantavel:** o disco foi marcado por uma pessoa (ORIGA e PAPILA) ou
veio das mascaras dos especialistas (REFUGE).

## Criterio de leitura

Regra de efeito: a diferenca media de AUC e maior que o maior desvio entre sementes dos dois bracos E tem o
mesmo sinal nas tres sementes. Senao, e empate. Tudo na base externa. Diferenca = braco_a - braco_b.

| Leitura | Se... | Entao... |
|---|---|---|
| T1. MARCADO_25 x AUTO_25 | efeito a favor em >= 2 das 3 bases | o detector e gargalo: planejar um detector novo |
| | efeito a favor em 1 base | indicio: confirmar em base nova antes de construir |
| | sem efeito a favor, com o limite de cima do IC95% < +0,05 em >= 2 bases | nao construir detector novo: o ganho possivel e pequeno |
| | outro caso | inconclusivo: faltam doentes; nao construir ainda |
| T2. MARCADO_25 x MARCADO_40 | efeito em >= 2 bases | adotar essa largura nos proximos estudos de recorte |
| T3. MARCADO_25 x HYBRID | efeito a favor em >= 2 bases | o recorte vale a pena se o disco for bem localizado: propor revisao de D12 e D14 |
| | senao | manter a HYBRID sem recorte, mesmo que o detector melhore |
| T4. Meta, por base | sensibilidade >= 0,95 e especificidade >= 0,50, com o limiar da validacao | meta atingida nessa base (exploratorio) |
| | nao atingiu, mas espec_roc95 >= 0,50 | a rede separa bem e o limiar nao se transfere: estudar calibracao local |
| | espec_roc95 < 0,50 tambem no MARCADO_25 | nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros |
| T5. Detector em todas as fotos | erro > 10% numa base | confirma C9 com a base inteira |

## Leitura automatica

- T1: nao construir detector novo: o ganho possivel e pequeno
- T2: sem largura melhor
- T3: o recorte vale a pena se o disco for bem localizado: propor revisao de D12 e D14
- T4, ORIGA: nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros
- T4, PAPILA: nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros
- T4, REFUGE: nem com o disco perfeito a rede separa bem: trazer mais dados, nao mais filtros

Rascunho a partir das tabelas; a conclusao e do relatorio numerado.

## Comparacoes na base externa (T1 a T3)

```
comparacao   base    braco_a    braco_b  media_a  media_b  diferenca  maior_desvio mesmo_sinal veredito  ic95_baixo  ic95_alto  sementes
        T1  ORIGA MARCADO_25    AUTO_25    0.743    0.748     -0.005         0.023         sim   empate      -0.039      0.016         3
        T1 PAPILA MARCADO_25    AUTO_25    0.749    0.789     -0.040         0.027         sim   efeito      -0.081     -0.009         3
        T1 REFUGE MARCADO_25    AUTO_25    0.875    0.868      0.008         0.018         nao   empate      -0.033      0.047         3
  T1_apoio  ORIGA MARCADO_40    AUTO_40    0.730    0.717      0.013         0.029         nao   empate      -0.015      0.035         3
  T1_apoio PAPILA MARCADO_40    AUTO_40    0.778    0.763      0.015         0.021         nao   empate      -0.013      0.061         3
  T1_apoio REFUGE MARCADO_40    AUTO_40    0.827    0.805      0.022         0.017         sim   efeito      -0.019      0.062         3
        T2  ORIGA MARCADO_25 MARCADO_40    0.743    0.730      0.013         0.023         nao   empate      -0.015      0.038         3
        T2 PAPILA MARCADO_25 MARCADO_40    0.749    0.778     -0.029         0.021         sim   efeito      -0.084      0.014         3
        T2 REFUGE MARCADO_25 MARCADO_40    0.875    0.827      0.049         0.018         sim   efeito       0.023      0.080         3
        T3  ORIGA MARCADO_25     HYBRID    0.743    0.696      0.047         0.023         sim   efeito      -0.012      0.083         3
        T3 PAPILA MARCADO_25     HYBRID    0.749    0.775     -0.026         0.043         nao   empate      -0.106      0.019         3
        T3 REFUGE MARCADO_25     HYBRID    0.875    0.777      0.098         0.027         sim   efeito       0.047      0.132         3
```

`T1_apoio` repete T1 com 4 DD e nao entra na contagem. IC95% por reamostragem de grupos sobre a nota
media das sementes.

## Meta: sensibilidade 0.95 e especificidade 0.5 (T4)

```
  base      braco    papel   auc     fn  n_pos  doentes_sem_disco  doentes_excluidos  sensibilidade  especificidade  espec_roc95 atingiu_meta  sementes_na_meta  sementes        leitura
 ORIGA    AUTO_25 politica 0.748 11.333    168                  0                  0          0.933           0.328        0.254          nao                 0         3 nao separa bem
 ORIGA    AUTO_40 politica 0.717 24.667    168                  0                  0          0.853           0.322        0.225          nao                 0         3 nao separa bem
 ORIGA     HYBRID politica 0.696 31.333    168                  0                  0          0.813           0.398        0.105          nao                 0         3 nao separa bem
 ORIGA MARCADO_25     teto 0.743 18.333    168                  0                  0          0.891           0.397        0.213          nao                 0         3 nao separa bem
 ORIGA MARCADO_40     teto 0.730 14.333    168                  0                  0          0.915           0.264        0.201          nao                 0         3 nao separa bem
PAPILA    AUTO_25 politica 0.789 24.333     83                  0                  0          0.707           0.737        0.216          nao                 0         3 nao separa bem
PAPILA    AUTO_40 politica 0.763 19.667     83                  0                  0          0.763           0.576        0.149          nao                 0         3 nao separa bem
PAPILA     HYBRID politica 0.775  0.000     83                  0                  0          1.000           0.003        0.277          nao                 0         3 nao separa bem
PAPILA MARCADO_25     teto 0.749 26.000     83                  0                  0          0.687           0.655        0.116          nao                 0         3 nao separa bem
PAPILA MARCADO_40     teto 0.778  4.333     83                  0                  0          0.948           0.233        0.270          nao                 0         3 nao separa bem
REFUGE    AUTO_25 politica 0.868 15.333     79                  0                  0          0.806           0.737        0.323          nao                 0         3 nao separa bem
REFUGE    AUTO_40 politica 0.805 13.667     79                  0                  0          0.827           0.528        0.232          nao                 0         3 nao separa bem
REFUGE     HYBRID politica 0.777  3.667     79                  0                  0          0.954           0.176        0.187          nao                 0         3 nao separa bem
REFUGE MARCADO_25     teto 0.875  7.667     79                  0                  0          0.903           0.569        0.227          nao                 0         3 nao separa bem
REFUGE MARCADO_40     teto 0.827  4.667     79                  0                  0          0.941           0.257        0.159          nao                 0         3 nao separa bem
```

Media das sementes na base externa. `fn` = glaucoma chamado de normal, entre os `n_pos` avaliados;
`doentes_sem_disco` e `doentes_excluidos` sairam antes e nao entram no `fn`. `espec_roc95` = especificidade no ponto da ROC do
teste com 95% de sensibilidade: so descritiva, nunca escolhe limiar nem braco.

## Detector do disco em todas as fotos (T5)

- T5: erro acima de 10% em: ORIGA, PAPILA

```
  base       classe  fotos  sem_disco  erros  taxa_erro  dist_dd_mediana  erro_raio_mediano  erro_raio_abs_mediano
 ORIGA        todas    649          0    113      0.174            0.000              0.000                  0.000
 ORIGA nao_glaucoma    481          0     74      0.154            0.000              0.000                  0.000
 ORIGA     glaucoma    168          0     39      0.232            0.000              0.000                  0.000
PAPILA        todas    405          0     43      0.106            0.000              0.000                  0.000
PAPILA nao_glaucoma    322          0     25      0.078            0.000              0.000                  0.000
PAPILA     glaucoma     83          0     18      0.217            0.000              0.000                  0.000
REFUGE        todas    798          0     25      0.031            0.221             -0.082                  0.090
REFUGE nao_glaucoma    719          0     21      0.029            0.224             -0.078                  0.086
REFUGE     glaucoma     79          0      4      0.051            0.144             -0.100                  0.104
```

Trava por confianca (nenhum corte e escolhido aqui):

```
  base  corte  erros  erros_barrados  acertos  acertos_barrados  taxa_acertos_barrados  cobertas  cobertas_aceitas  taxa_cobertas_aceitas  sem_disco  sem_disco_aceitas
 ORIGA  2.500    113               0      536                 1                  0.002       649               584                  0.900          0                  0
 ORIGA  3.000    113               1      536                 7                  0.013       649               401                  0.618          0                  0
 ORIGA  3.500    113               9      536                30                  0.056       649               279                  0.430          0                  0
 ORIGA  4.000    113              23      536               139                  0.259       649               226                  0.348          0                  0
 ORIGA  4.500    113              55      536               313                  0.584       649               185                  0.285          0                  0
PAPILA  2.500     43              26      362                12                  0.033       405               141                  0.348          0                  0
PAPILA  3.000     43              37      362                42                  0.116       405                33                  0.081          0                  0
PAPILA  3.500     43              40      362                96                  0.265       405                 5                  0.012          0                  0
PAPILA  4.000     43              43      362               154                  0.425       405                 2                  0.005          0                  0
PAPILA  4.500     43              43      362               213                  0.588       405                 1                  0.002          0                  0
REFUGE  2.500     25               1      773                 3                  0.004       798               683                  0.856          0                  0
REFUGE  3.000     25               3      773                16                  0.021       798               446                  0.559          0                  0
REFUGE  3.500     25              15      773               125                  0.162       798               165                  0.207          0                  0
REFUGE  4.000     25              23      773               274                  0.354       798                29                  0.036          0                  0
REFUGE  4.500     25              24      773               375                  0.485       798                 3                  0.004          0                  0
```

## Marcas, bases e fotos retiradas

controle REFUGE: 40 de 40 marcadas, 36 a ate 0.25 DD do centro, erro mediano do raio 9.3%: aprovado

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

Fotos excluidas pela pessoa ou sem disco localizavel (saem de todos os bracos, depois da divisao):

```
  base  rotulo  fotos  excluidas  sem_disco  avaliadas
 ORIGA       0    482          1          0        481
 ORIGA       1    168          0          0        168
PAPILA       0    322          0          0        322
PAPILA       1     83          0          0         83
REFUGE       0    719          0          0        719
REFUGE       1     79          0          0         79
```

Excluir foto ruim deixa o resultado mais otimista que no equipamento real, que tambem recebe fotos ruins.

## AUC dentro e fora (media das sementes)

```
  base      braco  auc_dentro  dentro_ic95_baixo  dentro_ic95_alto  auc_fora_mesmas  auc_fora  queda  sementes
 ORIGA    AUTO_25       0.790              0.703             0.882            0.740     0.748  0.050         3
 ORIGA    AUTO_40       0.755              0.664             0.853            0.713     0.717  0.042         3
 ORIGA     HYBRID       0.767              0.673             0.863            0.678     0.696  0.089         3
 ORIGA MARCADO_25       0.806              0.715             0.896            0.741     0.743  0.065         3
 ORIGA MARCADO_40       0.775              0.691             0.873            0.706     0.730  0.069         3
PAPILA    AUTO_25       0.859              0.775             0.960            0.801     0.789  0.058         3
PAPILA    AUTO_40       0.781              0.606             0.937            0.812     0.763 -0.032         3
PAPILA     HYBRID       0.815              0.696             0.940            0.800     0.775  0.016         3
PAPILA MARCADO_25       0.839              0.734             0.957            0.812     0.749  0.027         3
PAPILA MARCADO_40       0.787              0.604             0.950            0.805     0.778 -0.018         3
REFUGE    AUTO_25       0.937              0.889             0.986            0.852     0.868  0.085         3
REFUGE    AUTO_40       0.919              0.869             0.982            0.797     0.805  0.121         3
REFUGE     HYBRID       0.898              0.809             0.989            0.740     0.777  0.158         3
REFUGE MARCADO_25       0.892              0.827             0.975            0.800     0.875  0.092         3
REFUGE MARCADO_40       0.883              0.762             0.980            0.756     0.827  0.126         3
```

## Epocas

0 de 45 treinos tiveram a melhor epoca nas 2 ultimas permitidas (30).
