# Gondar: estudo EXPLORATORIO de quatro classes

Estudo de classificacao de pastas normal, dr, glaucoma, amd. Nao e triagem diagnostica validada.
Os rotulos vieram do manifesto da base, nao de uma avaliacao clinica independente.
Os agrupamentos usam o nome-base dos arquivos, NAO IDs de pacientes.
Possiveis duplicatas visuais e vieses de resolucao permanecem. Validacao externa ainda necessaria.
HYBRID e ALWAYS3 foram testados com um unico backbone compartilhado entre as tres vistas.
A tarefa nao equivale a tres modelos binarios independentes para RD, glaucoma e DMRI.
Os tempos de treinamento e inferencia deste estudo NAO sao tempos no Raspberry Pi 4.
A selecao do melhor estado ocorreu APENAS na validacao.

## Contagens por classe/particao

source_class  normal   dr  glaucoma  amd
split                                   
test             167  180       151   79
train            777  841       705  367
validation       167  180       151   79

## Linha de base baseada somente na resolucao

     split  accuracy  total  unknown_resolution majority_fallback
validation  0.622184    577                   0                dr
      test  0.636049    577                   0                dr

## Metricas

 seed      split  policy   n  accuracy  macro_f1  balanced_accuracy  macro_roc_auc_ovr
   42       test ALWAYS3 577  0.941075  0.945417           0.945771           0.992422
   42       test  COMMON 577  0.932409  0.936616           0.937493           0.991646
   42       test  HYBRID 577  0.923744  0.931754           0.930815           0.989667
   42 validation ALWAYS3 577  0.927210  0.931759           0.931733           0.990113
   42 validation  COMMON 577  0.930676  0.936301           0.935361           0.989834
   42 validation  HYBRID 577  0.920277  0.926722           0.926653           0.989277

## Diferencas pareadas no teste, A menos B

 seed split policy_a policy_b            metric  n_images  n_filename_groups  delta_a_minus_b  ci95_low  ci95_high
   42  test  ALWAYS3   COMMON          accuracy       577                576         0.008666 -0.003469   0.024286
   42  test  ALWAYS3   COMMON          macro_f1       577                576         0.008801 -0.002997   0.023540
   42  test  ALWAYS3   COMMON balanced_accuracy       577                576         0.008278 -0.002994   0.022628
   42  test  ALWAYS3   COMMON macro_roc_auc_ovr       577                576         0.000776 -0.000456   0.002204
   42  test  ALWAYS3   COMMON     recall_normal       577                576         0.000000 -0.029940   0.035928
   42  test  ALWAYS3   COMMON         recall_dr       577                576         0.000000  0.000000   0.000000
   42  test  ALWAYS3   COMMON   recall_glaucoma       577                576         0.033113  0.000000   0.069702
   42  test  ALWAYS3   COMMON        recall_amd       577                576         0.000000  0.000000   0.000000
   42  test  ALWAYS3   HYBRID          accuracy       577                576         0.017331  0.001735   0.032986
   42  test  ALWAYS3   HYBRID          macro_f1       577                576         0.013663 -0.001163   0.028179
   42  test  ALWAYS3   HYBRID balanced_accuracy       577                576         0.014956  0.001129   0.029224
   42  test  ALWAYS3   HYBRID macro_roc_auc_ovr       577                576         0.002755  0.000153   0.005034
   42  test  ALWAYS3   HYBRID     recall_normal       577                576         0.000000 -0.035928   0.041916
   42  test  ALWAYS3   HYBRID         recall_dr       577                576         0.033333  0.011111   0.061111
   42  test  ALWAYS3   HYBRID   recall_glaucoma       577                576         0.026490  0.000000   0.059603
   42  test  ALWAYS3   HYBRID        recall_amd       577                576         0.000000  0.000000   0.000000
   42  test   COMMON   HYBRID          accuracy       577                576         0.008666 -0.006939   0.024286
   42  test   COMMON   HYBRID          macro_f1       577                576         0.004862 -0.009980   0.019634
   42  test   COMMON   HYBRID balanced_accuracy       577                576         0.006678 -0.007115   0.020232
   42  test   COMMON   HYBRID macro_roc_auc_ovr       577                576         0.001979 -0.000534   0.004847
   42  test   COMMON   HYBRID     recall_normal       577                576         0.000000 -0.041916   0.041916
   42  test   COMMON   HYBRID         recall_dr       577                576         0.033333  0.011111   0.061111
   42  test   COMMON   HYBRID   recall_glaucoma       577                576        -0.006623 -0.039735   0.019868
   42  test   COMMON   HYBRID        recall_amd       577                576         0.000000  0.000000   0.000000

## Decisao

Nao declare vencedor clinico. Compare primeiro macro F1, recall por classe, IC95 e confundimento de resolucao.