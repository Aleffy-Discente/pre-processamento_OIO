# Vazamento por quase-duplicatas

Pares candidatos: 298; fortes (pHash <= 2 e dHash <= 4): 71.
Grupos de quase-duplicatas fortes: 64; com classes de pasta diferentes: 1.
Imagens de TESTE com copia forte no treino: 17 de 577 (2.9%).
Imagens de VALIDACAO com copia forte no treino: 5.

Por classe (teste):

  classe  n
glaucoma 17

## Desempenho dos modelos ja treinados

Se `somente_vazadas` for bem melhor que `teste_limpo`, parte do acerto vem de memorizar copias.

 seed  policy          subset   n  accuracy  macro_f1  recall_normal  recall_dr  recall_glaucoma  recall_amd
   42 ALWAYS3  teste_completo 577    0.9255    0.9325         0.9042     0.9889           0.8344      1.0000
   42 ALWAYS3 somente_vazadas  17    0.9412       NaN            NaN        NaN              NaN         NaN
   42 ALWAYS3     teste_limpo 560    0.9250    0.9296         0.9042     0.9889           0.8209      1.0000
   42  COMMON  teste_completo 577    0.9237    0.9309         0.9162     0.9722           0.8411      0.9873
   42  COMMON somente_vazadas  17    0.9412       NaN            NaN        NaN              NaN         NaN
   42  COMMON     teste_limpo 560    0.9232    0.9283         0.9162     0.9722           0.8284      0.9873
   42  HYBRID  teste_completo 577    0.9203    0.9284         0.9281     0.9667           0.8146      1.0000
   42  HYBRID somente_vazadas  17    0.8824       NaN            NaN        NaN              NaN         NaN
   42  HYBRID     teste_limpo 560    0.9214    0.9271         0.9281     0.9667           0.8060      1.0000
   43 ALWAYS3  teste_completo 577    0.9220    0.9284         0.8263     1.0000           0.8940      1.0000
   43 ALWAYS3 somente_vazadas  17    1.0000       NaN            NaN        NaN              NaN         NaN
   43 ALWAYS3     teste_limpo 560    0.9196    0.9246         0.8263     1.0000           0.8806      1.0000
   43  COMMON  teste_completo 577    0.9272    0.9319         0.9281     0.9944           0.8146      0.9873
   43  COMMON somente_vazadas  17    0.8824       NaN            NaN        NaN              NaN         NaN
   43  COMMON     teste_limpo 560    0.9286    0.9307         0.9281     0.9944           0.8060      0.9873
   43  HYBRID  teste_completo 577    0.9376    0.9418         0.8683     0.9944           0.9139      1.0000
   43  HYBRID somente_vazadas  17    1.0000       NaN            NaN        NaN              NaN         NaN
   43  HYBRID     teste_limpo 560    0.9357    0.9384         0.8683     0.9944           0.9030      1.0000
   44 ALWAYS3  teste_completo 577    0.9116    0.9182         0.8323     0.9944           0.8543      1.0000
   44 ALWAYS3 somente_vazadas  17    1.0000       NaN            NaN        NaN              NaN         NaN
   44 ALWAYS3     teste_limpo 560    0.9089    0.9133         0.8323     0.9944           0.8358      1.0000
   44  COMMON  teste_completo 577    0.9168    0.9229         0.8323     0.9944           0.8742      1.0000
   44  COMMON somente_vazadas  17    1.0000       NaN            NaN        NaN              NaN         NaN
   44  COMMON     teste_limpo 560    0.9143    0.9184         0.8323     0.9944           0.8582      1.0000
   44  HYBRID  teste_completo 577    0.9255    0.9302         0.9222     1.0000           0.8079      0.9873
   44  HYBRID somente_vazadas  17    0.8824       NaN            NaN        NaN              NaN         NaN
   44  HYBRID     teste_limpo 560    0.9268    0.9289         0.9222     1.0000           0.7985      0.9873

## Como usar

- `teste_limpo_ids.csv`: reavalie qualquer modelo apenas nessas imagens de teste.
- `grupos_quase_duplicatas.csv`: num split v2, mantenha cada `dup_cluster` inteiro numa unica particao.
- Pares fracos (pHash 3 a 5) tem muitos falsos positivos: revise visualmente antes de usar.
- Semelhanca perceptual nao comprova mesmo paciente; e um controle minimo, nao um ID de paciente.