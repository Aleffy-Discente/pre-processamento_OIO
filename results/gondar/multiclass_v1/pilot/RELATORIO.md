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

source_class  normal  dr  glaucoma  amd
split                                  
test              12  12        12   12
train             40  40        40   41
validation        12  12        12   12

## Linha de base baseada somente na resolucao

     split  accuracy  total  unknown_resolution majority_fallback
validation  0.729167     48                   0               amd
      test  0.625000     48                   1               amd

## Metricas

 seed      split  policy  n  accuracy  macro_f1  balanced_accuracy  macro_roc_auc_ovr
   42       test ALWAYS3 48  0.583333  0.544292           0.583333           0.891204
   42       test  COMMON 48  0.541667  0.485278           0.541667           0.893519
   42       test  HYBRID 48  0.541667  0.501575           0.541667           0.892940
   42 validation ALWAYS3 48  0.625000  0.586322           0.625000           0.931713
   42 validation  COMMON 48  0.625000  0.574277           0.625000           0.936343
   42 validation  HYBRID 48  0.604167  0.535215           0.604167           0.950231

## Diferencas pareadas no teste, A menos B

 seed split policy_a policy_b            metric  n_images  n_filename_groups  delta_a_minus_b  ci95_low  ci95_high
   42  test  ALWAYS3   COMMON          accuracy        48                 48         0.041667 -0.041667   0.125000
   42  test  ALWAYS3   COMMON          macro_f1        48                 48         0.059014 -0.038344   0.153677
   42  test  ALWAYS3   COMMON balanced_accuracy        48                 48         0.041667 -0.041667   0.125000
   42  test  ALWAYS3   COMMON macro_roc_auc_ovr        48                 48        -0.002315 -0.020255   0.016204
   42  test  ALWAYS3   COMMON     recall_normal        48                 48         0.083333 -0.210417   0.416667
   42  test  ALWAYS3   COMMON         recall_dr        48                 48         0.083333  0.000000   0.250000
   42  test  ALWAYS3   COMMON   recall_glaucoma        48                 48         0.000000  0.000000   0.000000
   42  test  ALWAYS3   COMMON        recall_amd        48                 48         0.000000  0.000000   0.000000
   42  test  ALWAYS3   HYBRID          accuracy        48                 48         0.041667 -0.041667   0.104167
   42  test  ALWAYS3   HYBRID          macro_f1        48                 48         0.042718 -0.042056   0.111776
   42  test  ALWAYS3   HYBRID balanced_accuracy        48                 48         0.041667 -0.041667   0.104167
   42  test  ALWAYS3   HYBRID macro_roc_auc_ovr        48                 48        -0.001736 -0.020833   0.018244
   42  test  ALWAYS3   HYBRID     recall_normal        48                 48         0.166667 -0.166667   0.416667
   42  test  ALWAYS3   HYBRID         recall_dr        48                 48         0.000000  0.000000   0.000000
   42  test  ALWAYS3   HYBRID   recall_glaucoma        48                 48         0.000000  0.000000   0.000000
   42  test  ALWAYS3   HYBRID        recall_amd        48                 48         0.000000  0.000000   0.000000
   42  test   COMMON   HYBRID          accuracy        48                 48         0.000000 -0.062500   0.062500
   42  test   COMMON   HYBRID          macro_f1        48                 48        -0.016296 -0.106654   0.052691
   42  test   COMMON   HYBRID balanced_accuracy        48                 48         0.000000 -0.062500   0.062500
   42  test   COMMON   HYBRID macro_roc_auc_ovr        48                 48         0.000579 -0.009259   0.008681
   42  test   COMMON   HYBRID     recall_normal        48                 48         0.083333  0.000000   0.250000
   42  test   COMMON   HYBRID         recall_dr        48                 48        -0.083333 -0.250000   0.000000
   42  test   COMMON   HYBRID   recall_glaucoma        48                 48         0.000000  0.000000   0.000000
   42  test   COMMON   HYBRID        recall_amd        48                 48         0.000000  0.000000   0.000000

## Decisao

Nao declare vencedor clinico. Compare primeiro macro F1, recall por classe, IC95 e confundimento de resolucao.