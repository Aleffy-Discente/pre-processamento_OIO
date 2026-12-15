# Consolidacao entre sementes (estudo EXPLORATORIO de quatro pastas)

Sementes completas usadas: 42, 43, 44.
Sementes incompletas (ignoradas na comparacao): nenhuma.

## Estabilidade no teste (media, desvio, minimo, maximo)

 policy  n_seeds    seeds  accuracy_mean  accuracy_sd  accuracy_min  accuracy_max  macro_f1_mean  macro_f1_sd  macro_f1_min  macro_f1_max  balanced_accuracy_mean  balanced_accuracy_sd  balanced_accuracy_min  balanced_accuracy_max  macro_roc_auc_ovr_mean  macro_roc_auc_ovr_sd  macro_roc_auc_ovr_min  macro_roc_auc_ovr_max  recall_amd_mean  recall_amd_min  recall_dr_mean  recall_dr_min  recall_glaucoma_mean  recall_glaucoma_min  recall_normal_mean  recall_normal_min
ALWAYS3        3 42 43 44         0.9197       0.0072        0.9116        0.9255         0.9264       0.0074        0.9182        0.9325                  0.9274                0.0063                 0.9203                 0.9319                  0.9902                0.0007                 0.9895                 0.9910           1.0000          1.0000          0.9944         0.9889                0.8609               0.8344              0.8543             0.8263
 COMMON        3 42 43 44         0.9226       0.0053        0.9168        0.9272         0.9286       0.0049        0.9229        0.9319                  0.9285                0.0030                 0.9252                 0.9311                  0.9894                0.0009                 0.9884                 0.9899           0.9916          0.9873          0.9870         0.9722                0.8433               0.8146              0.8922             0.8323
 HYBRID        3 42 43 44         0.9278       0.0089        0.9203        0.9376         0.9334       0.0073        0.9284        0.9418                  0.9336                0.0092                 0.9273                 0.9442                  0.9900                0.0016                 0.9885                 0.9917           0.9958          0.9873          0.9870         0.9667                0.8455               0.8079              0.9062             0.8683

## Diferencas pareadas: consistencia entre sementes

Uma vantagem so e candidata a estavel se tiver o mesmo sinal em todas as sementes.

policy_a policy_b          metric  n_seeds  mean_delta  min_delta  max_delta  seeds_a_better  seeds_b_better  seeds_ci_excludes_zero  same_sign_all_seeds
 ALWAYS3   COMMON        macro_f1        3     -0.0022    -0.0047     0.0016               1               2                       0                False
 ALWAYS3   COMMON recall_glaucoma        3      0.0177    -0.0199     0.0795               1               2                       1                False
 ALWAYS3   HYBRID        macro_f1        3     -0.0071    -0.0134     0.0041               1               2                       0                False
 ALWAYS3   HYBRID recall_glaucoma        3      0.0155    -0.0199     0.0464               2               1                       1                False
  COMMON   HYBRID        macro_f1        3     -0.0049    -0.0099     0.0025               1               2                       0                False
  COMMON   HYBRID recall_glaucoma        3     -0.0022    -0.0993     0.0662               2               1                       2                False

## Criterio de selecao do checkpoint

O criterio pre-definido continua sendo a MENOR PERDA de validacao. A coluna de F1 serve apenas para transparencia: trocar o criterio depois de ver o teste introduz vies de selecao.

 seed  policy  epochs_run  epoch_min_val_loss  val_f1_at_min_loss  epoch_max_val_f1  val_f1_max  same_epoch  total_training_s                      selected_criterion
   42 ALWAYS3           6                   3              0.9324                 6      0.9360       False          193.8072 menor perda de validacao (pre-definido)
   42  COMMON           6                   3              0.9291                 6      0.9406       False          245.6076 menor perda de validacao (pre-definido)
   42  HYBRID           6                   3              0.9276                 6      0.9354       False          199.6415 menor perda de validacao (pre-definido)
   43 ALWAYS3           6                   3              0.9323                 3      0.9323        True          151.8715 menor perda de validacao (pre-definido)
   43  COMMON           8                   8              0.9387                 8      0.9387        True          204.8795 menor perda de validacao (pre-definido)
   43  HYBRID           8                   5              0.9307                 5      0.9307        True          202.5441 menor perda de validacao (pre-definido)
   44 ALWAYS3           8                   5              0.9264                 4      0.9356       False          203.2105 menor perda de validacao (pre-definido)
   44  COMMON           8                   7              0.9352                 7      0.9352        True          208.0984 menor perda de validacao (pre-definido)
   44  HYBRID           8                   7              0.9337                 7      0.9337        True          202.8761 menor perda de validacao (pre-definido)

## Reanalise no recorte 512x512 (normal, RD, glaucoma)

 seed      split  policy   n  accuracy  recall_normal  recall_dr  recall_glaucoma  macro_f1_3classes  balanced_accuracy_3classes
   42       test ALWAYS3 366    0.8880         0.9012     1.0000           0.4048             0.7767                      0.7687
   42       test  COMMON 366    0.8962         0.9136     1.0000           0.4286             0.7921                      0.7807
   42       test  HYBRID 366    0.8880         0.9259     0.9938           0.3333             0.7617                      0.7510
   42 validation ALWAYS3 379    0.8945         0.9250     1.0000           0.4400             0.8015                      0.7883
   42 validation  COMMON 379    0.8918         0.9187     1.0000           0.4400             0.7982                      0.7863
   42 validation  HYBRID 379    0.8918         0.9313     1.0000           0.4000             0.7907                      0.7771
   43       test ALWAYS3 366    0.8907         0.8457     1.0000           0.6429             0.8200                      0.8295
   43       test  COMMON 366    0.8934         0.9259     1.0000           0.3571             0.7741                      0.7610
   43       test  HYBRID 366    0.9071         0.8642     0.9938           0.7381             0.8480                      0.8654
   43 validation ALWAYS3 379    0.8918         0.8625     1.0000           0.6200             0.8242                      0.8275
   43 validation  COMMON 379    0.9024         0.9437     0.9941           0.4600             0.8163                      0.7993
   43 validation  HYBRID 379    0.8971         0.8688     1.0000           0.6400             0.8328                      0.8363
   44       test ALWAYS3 366    0.8661         0.8272     1.0000           0.5000             0.7722                      0.7757
   44       test  COMMON 366    0.8770         0.8333     1.0000           0.5714             0.7919                      0.8016
   44       test  HYBRID 366    0.8852         0.9198     1.0000           0.3095             0.7548                      0.7431
   44 validation ALWAYS3 379    0.8865         0.8812     1.0000           0.5200             0.8059                      0.8004
   44 validation  COMMON 379    0.9050         0.8875     1.0000           0.6400             0.8424                      0.8425
   44 validation  HYBRID 379    0.8971         0.9375     1.0000           0.4200             0.8010                      0.7858

## Limites

- Rotulos sao pastas de origem, nao diagnosticos independentes.
- O teste ja foi consultado; serve para estabilidade, nao para confirmacao.
- Nao declarar vencedor clinico com base neste relatorio.