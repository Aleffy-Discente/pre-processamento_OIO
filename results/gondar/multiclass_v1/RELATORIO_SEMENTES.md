# Consolidacao entre sementes (estudo EXPLORATORIO de quatro pastas)

Sementes completas usadas: 42.
Sementes incompletas (ignoradas na comparacao): nenhuma.

**ATENCAO:** apenas 1 semente(s). O plano pede pelo menos 42, 43 e 44 antes de falar em estabilidade. Rode `scripts\treinar_sementes.bat`.

## Estabilidade no teste (media, desvio, minimo, maximo)

 policy  n_seeds seeds  accuracy_mean  accuracy_sd  accuracy_min  accuracy_max  macro_f1_mean  macro_f1_sd  macro_f1_min  macro_f1_max  balanced_accuracy_mean  balanced_accuracy_sd  balanced_accuracy_min  balanced_accuracy_max  macro_roc_auc_ovr_mean  macro_roc_auc_ovr_sd  macro_roc_auc_ovr_min  macro_roc_auc_ovr_max  recall_amd_mean  recall_amd_min  recall_dr_mean  recall_dr_min  recall_glaucoma_mean  recall_glaucoma_min  recall_normal_mean  recall_normal_min
ALWAYS3        1    42         0.9411          NaN        0.9411        0.9411         0.9454          NaN        0.9454        0.9454                  0.9458                   NaN                 0.9458                 0.9458                  0.9924                   NaN                 0.9924                 0.9924           1.0000          1.0000          1.0000         1.0000                0.8609               0.8609              0.9222             0.9222
 COMMON        1    42         0.9324          NaN        0.9324        0.9324         0.9366          NaN        0.9366        0.9366                  0.9375                   NaN                 0.9375                 0.9375                  0.9916                   NaN                 0.9916                 0.9916           1.0000          1.0000          1.0000         1.0000                0.8278               0.8278              0.9222             0.9222
 HYBRID        1    42         0.9237          NaN        0.9237        0.9237         0.9318          NaN        0.9318        0.9318                  0.9308                   NaN                 0.9308                 0.9308                  0.9897                   NaN                 0.9897                 0.9897           1.0000          1.0000          0.9667         0.9667                0.8344               0.8344              0.9222             0.9222

## Diferencas pareadas: consistencia entre sementes

Uma vantagem so e candidata a estavel se tiver o mesmo sinal em todas as sementes.

policy_a policy_b          metric  n_seeds  mean_delta  min_delta  max_delta  seeds_a_better  seeds_b_better  seeds_ci_excludes_zero  same_sign_all_seeds
 ALWAYS3   COMMON        macro_f1        1      0.0088     0.0088     0.0088               1               0                       0                 True
 ALWAYS3   COMMON recall_glaucoma        1      0.0331     0.0331     0.0331               1               0                       0                 True
 ALWAYS3   HYBRID        macro_f1        1      0.0137     0.0137     0.0137               1               0                       0                 True
 ALWAYS3   HYBRID recall_glaucoma        1      0.0265     0.0265     0.0265               1               0                       0                 True
  COMMON   HYBRID        macro_f1        1      0.0049     0.0049     0.0049               1               0                       0                 True
  COMMON   HYBRID recall_glaucoma        1     -0.0066    -0.0066    -0.0066               0               1                       0                 True

## Criterio de selecao do checkpoint

O criterio pre-definido continua sendo a MENOR PERDA de validacao. A coluna de F1 serve apenas para transparencia: trocar o criterio depois de ver o teste introduz vies de selecao.

 seed  policy  epochs_run  epoch_min_val_loss  val_f1_at_min_loss  epoch_max_val_f1  val_f1_max  same_epoch  total_training_s                      selected_criterion
   42 ALWAYS3           8                   5              0.9318                 6      0.9389       False         1424.7590 menor perda de validacao (pre-definido)
   42  COMMON           8                   5              0.9363                 6      0.9437       False         1475.7806 menor perda de validacao (pre-definido)
   42  HYBRID           6                   3              0.9267                 6      0.9439       False         1145.2017 menor perda de validacao (pre-definido)

## Reanalise no recorte 512x512 (normal, RD, glaucoma)

 seed      split  policy   n  accuracy  recall_normal  recall_dr  recall_glaucoma  macro_f1_3classes  balanced_accuracy_3classes
   42       test ALWAYS3 366    0.9071         0.9198     1.0000           0.5000             0.8192                      0.8066
   42       test  COMMON 366    0.8934         0.9198     1.0000           0.3810             0.7839                      0.7669
   42       test  HYBRID 366    0.8962         0.9198     1.0000           0.4048             0.7864                      0.7748
   42 validation ALWAYS3 379    0.8918         0.9500     1.0000           0.3400             0.7780                      0.7633
   42 validation  COMMON 379    0.8971         0.9437     1.0000           0.4000             0.7972                      0.7812
   42 validation  HYBRID 379    0.8918         0.9313     1.0000           0.4000             0.7907                      0.7771

## Limites

- Rotulos sao pastas de origem, nao diagnosticos independentes.
- O teste ja foi consultado; serve para estabilidade, nao para confirmacao.
- Nao declarar vencedor clinico com base neste relatorio.