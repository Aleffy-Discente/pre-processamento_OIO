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
   42       test ALWAYS3 577  0.925477  0.932461           0.931879           0.990130
   42       test  COMMON 577  0.923744  0.930858           0.929198           0.989860
   42       test  HYBRID 577  0.920277  0.928358           0.927345           0.989752
   42 validation ALWAYS3 577  0.925477  0.932412           0.931512           0.990132
   42 validation  COMMON 577  0.922010  0.929120           0.928359           0.989469
   42 validation  HYBRID 577  0.920277  0.927610           0.926653           0.989808
   43       test ALWAYS3 577  0.922010  0.928438           0.930097           0.990992
   43       test  COMMON 577  0.927210  0.931910           0.931125           0.989849
   43       test  HYBRID 577  0.937608  0.941809           0.944154           0.991683
   43 validation ALWAYS3 577  0.925477  0.932337           0.932615           0.989411
   43 validation  COMMON 577  0.932409  0.938744           0.937658           0.989618
   43 validation  HYBRID 577  0.925477  0.930748           0.932723           0.988694
   44       test ALWAYS3 577  0.911612  0.918163           0.920271           0.989529
   44       test  COMMON 577  0.916811  0.922896           0.925238           0.988364
   44       test  HYBRID 577  0.925477  0.930178           0.929361           0.988513
   44 validation ALWAYS3 577  0.918544  0.926401           0.925999           0.990512
   44 validation  COMMON 577  0.928943  0.935180           0.936092           0.989974
   44 validation  HYBRID 577  0.927210  0.933733           0.932742           0.989516

## Diferencas pareadas no teste, A menos B

 seed split policy_a policy_b            metric  n_images  n_filename_groups  delta_a_minus_b  ci95_low  ci95_high
   42  test  ALWAYS3   COMMON          accuracy       577                576         0.001733 -0.012132   0.015598
   42  test  ALWAYS3   COMMON          macro_f1       577                576         0.001603 -0.011240   0.014114
   42  test  ALWAYS3   COMMON balanced_accuracy       577                576         0.002682 -0.011063   0.015421
   42  test  ALWAYS3   COMMON macro_roc_auc_ovr       577                576         0.000270 -0.001182   0.001592
   42  test  ALWAYS3   COMMON     recall_normal       577                576        -0.011976 -0.041916   0.011976
   42  test  ALWAYS3   COMMON         recall_dr       577                576         0.016667  0.002639   0.038889
   42  test  ALWAYS3   COMMON   recall_glaucoma       577                576        -0.006623 -0.039735   0.019868
   42  test  ALWAYS3   COMMON        recall_amd       577                576         0.012658  0.000000   0.038462
   42  test  ALWAYS3   HYBRID          accuracy       577                576         0.005199 -0.007848   0.019952
   42  test  ALWAYS3   HYBRID          macro_f1       577                576         0.004103 -0.007727   0.017075
   42  test  ALWAYS3   HYBRID balanced_accuracy       577                576         0.004534 -0.007387   0.017746
   42  test  ALWAYS3   HYBRID macro_roc_auc_ovr       577                576         0.000378 -0.001001   0.001699
   42  test  ALWAYS3   HYBRID     recall_normal       577                576        -0.023952 -0.051048  -0.005988
   42  test  ALWAYS3   HYBRID         recall_dr       577                576         0.022222  0.005556   0.047361
   42  test  ALWAYS3   HYBRID   recall_glaucoma       577                576         0.019868 -0.013245   0.059603
   42  test  ALWAYS3   HYBRID        recall_amd       577                576         0.000000  0.000000   0.000000
   42  test   COMMON   HYBRID          accuracy       577                576         0.003466 -0.010399   0.016489
   42  test   COMMON   HYBRID          macro_f1       577                576         0.002499 -0.009807   0.014614
   42  test   COMMON   HYBRID balanced_accuracy       577                576         0.001853 -0.011775   0.014342
   42  test   COMMON   HYBRID macro_roc_auc_ovr       577                576         0.000108 -0.000971   0.001320
   42  test   COMMON   HYBRID     recall_normal       577                576        -0.011976 -0.035928   0.011976
   42  test   COMMON   HYBRID         recall_dr       577                576         0.005556 -0.011111   0.027778
   42  test   COMMON   HYBRID   recall_glaucoma       577                576         0.026490  0.000000   0.059603
   42  test   COMMON   HYBRID        recall_amd       577                576        -0.012658 -0.038462   0.000000
   43  test  ALWAYS3   COMMON          accuracy       577                576        -0.005199 -0.024263   0.013877
   43  test  ALWAYS3   COMMON          macro_f1       577                576        -0.003472 -0.021275   0.015542
   43  test  ALWAYS3   COMMON balanced_accuracy       577                576        -0.001028 -0.018092   0.017152
   43  test  ALWAYS3   COMMON macro_roc_auc_ovr       577                576         0.001143 -0.002035   0.004244
   43  test  ALWAYS3   COMMON     recall_normal       577                576        -0.101796 -0.155689  -0.053892
   43  test  ALWAYS3   COMMON         recall_dr       577                576         0.005556  0.000000   0.016667
   43  test  ALWAYS3   COMMON   recall_glaucoma       577                576         0.079470  0.033113   0.125828
   43  test  ALWAYS3   COMMON        recall_amd       577                576         0.012658  0.000000   0.037037
   43  test  ALWAYS3   HYBRID          accuracy       577                576        -0.015598 -0.034694   0.002641
   43  test  ALWAYS3   HYBRID          macro_f1       577                576        -0.013371 -0.032202   0.004123
   43  test  ALWAYS3   HYBRID balanced_accuracy       577                576        -0.014057 -0.031642   0.002185
   43  test  ALWAYS3   HYBRID macro_roc_auc_ovr       577                576        -0.000691 -0.003041   0.001630
   43  test  ALWAYS3   HYBRID     recall_normal       577                576        -0.041916 -0.089820   0.005988
   43  test  ALWAYS3   HYBRID         recall_dr       577                576         0.005556  0.000000   0.019583
   43  test  ALWAYS3   HYBRID   recall_glaucoma       577                576        -0.019868 -0.066225   0.013245
   43  test  ALWAYS3   HYBRID        recall_amd       577                576         0.000000  0.000000   0.000000
   43  test   COMMON   HYBRID          accuracy       577                576        -0.010399 -0.029439   0.007856
   43  test   COMMON   HYBRID          macro_f1       577                576        -0.009899 -0.028475   0.008312
   43  test   COMMON   HYBRID balanced_accuracy       577                576        -0.013029 -0.030309   0.004761
   43  test   COMMON   HYBRID macro_roc_auc_ovr       577                576        -0.001834 -0.004933   0.000971
   43  test   COMMON   HYBRID     recall_normal       577                576         0.059880  0.011976   0.107784
   43  test   COMMON   HYBRID         recall_dr       577                576         0.000000 -0.016667   0.016667
   43  test   COMMON   HYBRID   recall_glaucoma       577                576        -0.099338 -0.152318  -0.052980
   43  test   COMMON   HYBRID        recall_amd       577                576        -0.012658 -0.037037   0.000000
   44  test  ALWAYS3   COMMON          accuracy       577                576        -0.005199 -0.022512   0.013853
   44  test  ALWAYS3   COMMON          macro_f1       577                576        -0.004733 -0.021270   0.012774
   44  test  ALWAYS3   COMMON balanced_accuracy       577                576        -0.004967 -0.020285   0.011272
   44  test  ALWAYS3   COMMON macro_roc_auc_ovr       577                576         0.001164 -0.001589   0.004153
   44  test  ALWAYS3   COMMON     recall_normal       577                576         0.000000 -0.041916   0.041916
   44  test  ALWAYS3   COMMON         recall_dr       577                576         0.000000 -0.016667   0.016667
   44  test  ALWAYS3   COMMON   recall_glaucoma       577                576        -0.019868 -0.059603   0.019868
   44  test  ALWAYS3   COMMON        recall_amd       577                576         0.000000  0.000000   0.000000
   44  test  ALWAYS3   HYBRID          accuracy       577                576        -0.013865 -0.031250   0.005199
   44  test  ALWAYS3   HYBRID          macro_f1       577                576        -0.012015 -0.029674   0.006535
   44  test  ALWAYS3   HYBRID balanced_accuracy       577                576        -0.009090 -0.026260   0.008335
   44  test  ALWAYS3   HYBRID macro_roc_auc_ovr       577                576         0.001016 -0.001256   0.003830
   44  test  ALWAYS3   HYBRID     recall_normal       577                576        -0.089820 -0.137725  -0.044760
   44  test  ALWAYS3   HYBRID         recall_dr       577                576        -0.005556 -0.016667   0.000000
   44  test  ALWAYS3   HYBRID   recall_glaucoma       577                576         0.046358  0.013245   0.092715
   44  test  ALWAYS3   HYBRID        recall_amd       577                576         0.012658  0.000000   0.037037
   44  test   COMMON   HYBRID          accuracy       577                576        -0.008666 -0.026042   0.008681
   44  test   COMMON   HYBRID          macro_f1       577                576        -0.007282 -0.025405   0.010287
   44  test   COMMON   HYBRID balanced_accuracy       577                576        -0.004123 -0.020765   0.012445
   44  test   COMMON   HYBRID macro_roc_auc_ovr       577                576        -0.000149 -0.001861   0.001534
   44  test   COMMON   HYBRID     recall_normal       577                576        -0.089820 -0.134880  -0.047904
   44  test   COMMON   HYBRID         recall_dr       577                576        -0.005556 -0.016667   0.000000
   44  test   COMMON   HYBRID   recall_glaucoma       577                576         0.066225  0.026490   0.112583
   44  test   COMMON   HYBRID        recall_amd       577                576         0.012658  0.000000   0.043202

## Decisao

Nao declare vencedor clinico. Compare primeiro macro F1, recall por classe, IC95 e confundimento de resolucao.