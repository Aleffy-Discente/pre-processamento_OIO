# Consolidacao entre sementes (estudo EXPLORATORIO de quatro pastas)

Sementes completas usadas: 42, 43, 44.
Sementes incompletas (ignoradas na comparacao): nenhuma.

## Estabilidade no teste (media, desvio, minimo, maximo)

       policy  n_seeds    seeds  accuracy_mean  accuracy_sd  accuracy_min  accuracy_max  macro_f1_mean  macro_f1_sd  macro_f1_min  macro_f1_max  balanced_accuracy_mean  balanced_accuracy_sd  balanced_accuracy_min  balanced_accuracy_max  macro_roc_auc_ovr_mean  macro_roc_auc_ovr_sd  macro_roc_auc_ovr_min  macro_roc_auc_ovr_max  recall_amd_mean  recall_amd_min  recall_dr_mean  recall_dr_min  recall_glaucoma_mean  recall_glaucoma_min  recall_normal_mean  recall_normal_min
      ALWAYS3        3 42 43 44         0.9197       0.0072        0.9116        0.9255         0.9264       0.0074        0.9182        0.9325                  0.9274                0.0063                 0.9203                 0.9319                  0.9902                0.0007                 0.9895                 0.9910           1.0000          1.0000          0.9944         0.9889                0.8609               0.8344              0.8543             0.8263
ALWAYS3_DISCO        3 42 43 44         0.9307       0.0131        0.9185        0.9445         0.9368       0.0119        0.9262        0.9497                  0.9370                0.0120                 0.9261                 0.9499                  0.9913                0.0017                 0.9900                 0.9932           1.0000          1.0000          0.9963         0.9944                0.8675               0.8477              0.8842             0.8623
       COMMON        3 42 43 44         0.9226       0.0053        0.9168        0.9272         0.9286       0.0049        0.9229        0.9319                  0.9285                0.0030                 0.9252                 0.9311                  0.9894                0.0009                 0.9884                 0.9899           0.9916          0.9873          0.9870         0.9722                0.8433               0.8146              0.8922             0.8323
 COMMON_DISCO        3 42 43 44         0.9191       0.0089        0.9116        0.9289         0.9251       0.0091        0.9166        0.9347                  0.9256                0.0083                 0.9178                 0.9344                  0.9892                0.0021                 0.9868                 0.9905           1.0000          1.0000          0.9815         0.9667                0.7969               0.7483              0.9242             0.9042
       HYBRID        3 42 43 44         0.9278       0.0089        0.9203        0.9376         0.9334       0.0073        0.9284        0.9418                  0.9336                0.0092                 0.9273                 0.9442                  0.9900                0.0016                 0.9885                 0.9917           0.9958          0.9873          0.9870         0.9667                0.8455               0.8079              0.9062             0.8683
 HYBRID_DISCO        3 42 43 44         0.9180       0.0078        0.9099        0.9255         0.9258       0.0062        0.9199        0.9322                  0.9258                0.0061                 0.9194                 0.9315                  0.9885                0.0007                 0.9880                 0.9893           1.0000          1.0000          0.9833         0.9556                0.8455               0.8212              0.8743             0.8383

## Diferencas pareadas: consistencia entre sementes

Uma vantagem so e candidata a estavel se tiver o mesmo sinal em todas as sementes.

     policy_a      policy_b          metric  n_seeds  mean_delta  min_delta  max_delta  seeds_a_better  seeds_b_better  seeds_ci_excludes_zero  same_sign_all_seeds
      ALWAYS3 ALWAYS3_DISCO        macro_f1        3     -0.0104    -0.0212    -0.0021               0               3                       1                 True
      ALWAYS3 ALWAYS3_DISCO recall_glaucoma        3     -0.0066    -0.0132     0.0066               1               2                       0                False
      ALWAYS3        COMMON        macro_f1        3     -0.0022    -0.0047     0.0016               1               2                       0                False
      ALWAYS3        COMMON recall_glaucoma        3      0.0177    -0.0199     0.0795               1               2                       1                False
      ALWAYS3  COMMON_DISCO        macro_f1        3      0.0013    -0.0165     0.0118               2               1                       0                False
      ALWAYS3  COMMON_DISCO recall_glaucoma        3      0.0640     0.0066     0.1457               3               0                       1                 True
      ALWAYS3        HYBRID        macro_f1        3     -0.0071    -0.0134     0.0041               1               2                       0                False
      ALWAYS3        HYBRID recall_glaucoma        3      0.0155    -0.0199     0.0464               2               1                       1                False
      ALWAYS3  HYBRID_DISCO        macro_f1        3      0.0006    -0.0141     0.0126               2               1                       0                False
      ALWAYS3  HYBRID_DISCO recall_glaucoma        3      0.0155    -0.0132     0.0331               2               1                       0                False
ALWAYS3_DISCO        COMMON        macro_f1        3      0.0082     0.0033     0.0177               3               0                       1                 True
ALWAYS3_DISCO        COMMON recall_glaucoma        3      0.0243    -0.0265     0.0927               2               1                       1                False
ALWAYS3_DISCO  COMMON_DISCO        macro_f1        3      0.0117    -0.0085     0.0330               2               1                       1                False
ALWAYS3_DISCO  COMMON_DISCO recall_glaucoma        3      0.0706     0.0199     0.1589               3               0                       1                 True
ALWAYS3_DISCO        HYBRID        macro_f1        3      0.0033    -0.0040     0.0078               2               1                       0                False
ALWAYS3_DISCO        HYBRID recall_glaucoma        3      0.0221    -0.0066     0.0397               2               1                       0                False
ALWAYS3_DISCO  HYBRID_DISCO        macro_f1        3      0.0110    -0.0061     0.0244               2               1                       1                False
ALWAYS3_DISCO  HYBRID_DISCO recall_glaucoma        3      0.0221     0.0000     0.0397               2               0                       1                False
       COMMON  COMMON_DISCO        macro_f1        3      0.0035    -0.0118     0.0153               2               1                       0                False
       COMMON  COMMON_DISCO recall_glaucoma        3      0.0464     0.0132     0.0662               3               0                       2                 True
       COMMON        HYBRID        macro_f1        3     -0.0049    -0.0099     0.0025               1               2                       0                False
       COMMON        HYBRID recall_glaucoma        3     -0.0022    -0.0993     0.0662               2               1                       2                False
       COMMON  HYBRID_DISCO        macro_f1        3      0.0028    -0.0093     0.0110               2               1                       0                False
       COMMON  HYBRID_DISCO recall_glaucoma        3     -0.0022    -0.0530     0.0530               1               2                       2                False
 COMMON_DISCO        HYBRID        macro_f1        3     -0.0084    -0.0252     0.0045               1               2                       1                False
 COMMON_DISCO        HYBRID recall_glaucoma        3     -0.0486    -0.1656     0.0132               2               1                       1                False
 COMMON_DISCO  HYBRID_DISCO        macro_f1        3     -0.0007    -0.0086     0.0040               2               1                       0                False
 COMMON_DISCO  HYBRID_DISCO recall_glaucoma        3     -0.0486    -0.1192    -0.0066               0               3                       1                 True
       HYBRID  HYBRID_DISCO        macro_f1        3      0.0077    -0.0020     0.0166               2               1                       0                False
       HYBRID  HYBRID_DISCO recall_glaucoma        3      0.0000    -0.0331     0.0464               1               2                       1                False

## Criterio de selecao do checkpoint

O criterio pre-definido continua sendo a MENOR PERDA de validacao. A coluna de F1 serve apenas para transparencia: trocar o criterio depois de ver o teste introduz vies de selecao.

 seed        policy  epochs_run  epoch_min_val_loss  val_f1_at_min_loss  epoch_max_val_f1  val_f1_max  same_epoch  total_training_s                      selected_criterion
   42       ALWAYS3           6                   3              0.9324                 6      0.9360       False          641.3235 menor perda de validacao (pre-definido)
   42 ALWAYS3_DISCO           6                   3              0.9339                 6      0.9356       False          984.4700 menor perda de validacao (pre-definido)
   42        COMMON           6                   3              0.9291                 6      0.9406       False          507.4159 menor perda de validacao (pre-definido)
   42  COMMON_DISCO           7                   4              0.9355                 3      0.9369       False          900.6100 menor perda de validacao (pre-definido)
   42        HYBRID           6                   3              0.9276                 6      0.9354       False          552.5660 menor perda de validacao (pre-definido)
   42  HYBRID_DISCO           7                   4              0.9315                 6      0.9326       False          918.9085 menor perda de validacao (pre-definido)
   43       ALWAYS3           6                   3              0.9323                 3      0.9323        True          192.5073 menor perda de validacao (pre-definido)
   43 ALWAYS3_DISCO           8                   6              0.9459                 6      0.9459        True          240.5250 menor perda de validacao (pre-definido)
   43        COMMON           8                   8              0.9387                 8      0.9387        True          274.1678 menor perda de validacao (pre-definido)
   43  COMMON_DISCO           5                   2              0.9170                 5      0.9231       False          188.0525 menor perda de validacao (pre-definido)
   43        HYBRID           8                   5              0.9307                 5      0.9307        True          251.0516 menor perda de validacao (pre-definido)
   43  HYBRID_DISCO           6                   3              0.9222                 3      0.9222        True          233.6942 menor perda de validacao (pre-definido)
   44       ALWAYS3           8                   5              0.9264                 4      0.9356       False          249.7891 menor perda de validacao (pre-definido)
   44 ALWAYS3_DISCO           8                   5              0.9315                 6      0.9374       False          258.2796 menor perda de validacao (pre-definido)
   44        COMMON           8                   7              0.9352                 7      0.9352        True          268.8796 menor perda de validacao (pre-definido)
   44  COMMON_DISCO           7                   4              0.9263                 7      0.9317       False          228.4624 menor perda de validacao (pre-definido)
   44        HYBRID           8                   7              0.9337                 7      0.9337        True          291.8040 menor perda de validacao (pre-definido)
   44  HYBRID_DISCO           8                   6              0.9360                 6      0.9360        True          245.6739 menor perda de validacao (pre-definido)

## Reanalise no recorte 512x512 (normal, RD, glaucoma)

 seed      split        policy   n  accuracy  recall_normal  recall_dr  recall_glaucoma  macro_f1_3classes  balanced_accuracy_3classes
   42       test       ALWAYS3 366    0.8880         0.9012     1.0000           0.4048             0.7767                      0.7687
   42       test ALWAYS3_DISCO 366    0.8907         0.8951     1.0000           0.4524             0.7887                      0.7825
   42       test        COMMON 366    0.8962         0.9136     1.0000           0.4286             0.7921                      0.7807
   42       test  COMMON_DISCO 366    0.8798         0.9012     0.9877           0.3810             0.7691                      0.7566
   42       test        HYBRID 366    0.8880         0.9259     0.9938           0.3333             0.7617                      0.7510
   42       test  HYBRID_DISCO 366    0.8798         0.8704     1.0000           0.4524             0.7761                      0.7743
   42 validation       ALWAYS3 379    0.8945         0.9250     1.0000           0.4400             0.8015                      0.7883
   42 validation ALWAYS3_DISCO 379    0.8997         0.9250     1.0000           0.4800             0.8148                      0.8017
   42 validation        COMMON 379    0.8918         0.9187     1.0000           0.4400             0.7982                      0.7863
   42 validation  COMMON_DISCO 379    0.8971         0.9187     1.0000           0.4800             0.8115                      0.7996
   42 validation        HYBRID 379    0.8918         0.9313     1.0000           0.4000             0.7907                      0.7771
   42 validation  HYBRID_DISCO 379    0.8945         0.9125     0.9941           0.5000             0.8128                      0.8022
   43       test       ALWAYS3 366    0.8907         0.8457     1.0000           0.6429             0.8200                      0.8295
   43       test ALWAYS3_DISCO 366    0.9153         0.8889     1.0000           0.6905             0.8529                      0.8598
   43       test        COMMON 366    0.8934         0.9259     1.0000           0.3571             0.7741                      0.7610
   43       test  COMMON_DISCO 366    0.8798         0.9568     1.0000           0.1190             0.6883                      0.6919
   43       test        HYBRID 366    0.9071         0.8642     0.9938           0.7381             0.8480                      0.8654
   43       test  HYBRID_DISCO 366    0.8798         0.8457     1.0000           0.5476             0.7947                      0.7978
   43 validation       ALWAYS3 379    0.8918         0.8625     1.0000           0.6200             0.8242                      0.8275
   43 validation ALWAYS3_DISCO 379    0.9156         0.9062     1.0000           0.6600             0.8580                      0.8554
   43 validation        COMMON 379    0.9024         0.9437     0.9941           0.4600             0.8163                      0.7993
   43 validation  COMMON_DISCO 379    0.8813         0.9812     0.9941           0.1800             0.7215                      0.7184
   43 validation        HYBRID 379    0.8971         0.8688     1.0000           0.6400             0.8328                      0.8363
   43 validation  HYBRID_DISCO 379    0.8786         0.8438     1.0000           0.5800             0.8040                      0.8079
   44       test       ALWAYS3 366    0.8661         0.8272     1.0000           0.5000             0.7722                      0.7757
   44       test ALWAYS3_DISCO 366    0.8743         0.8580     1.0000           0.4524             0.7709                      0.7701
   44       test        COMMON 366    0.8770         0.8333     1.0000           0.5714             0.7919                      0.8016
   44       test  COMMON_DISCO 366    0.8962         0.9383     1.0000           0.3333             0.7744                      0.7572
   44       test        HYBRID 366    0.8852         0.9198     1.0000           0.3095             0.7548                      0.7431
   44       test  HYBRID_DISCO 366    0.8852         0.9074     1.0000           0.3571             0.7658                      0.7549
   44 validation       ALWAYS3 379    0.8865         0.8812     1.0000           0.5200             0.8059                      0.8004
   44 validation ALWAYS3_DISCO 379    0.8918         0.8938     1.0000           0.5200             0.8112                      0.8046
   44 validation        COMMON 379    0.9050         0.8875     1.0000           0.6400             0.8424                      0.8425
   44 validation  COMMON_DISCO 379    0.8892         0.9250     1.0000           0.4000             0.7889                      0.7750
   44 validation        HYBRID 379    0.8971         0.9375     1.0000           0.4200             0.8010                      0.7858
   44 validation  HYBRID_DISCO 379    0.8997         0.9313     1.0000           0.4600             0.8114                      0.7971

## Limites

- Rotulos sao pastas de origem, nao diagnosticos independentes.
- O teste ja foi consultado; serve para estabilidade, nao para confirmacao.
- Nao declarar vencedor clinico com base neste relatorio.