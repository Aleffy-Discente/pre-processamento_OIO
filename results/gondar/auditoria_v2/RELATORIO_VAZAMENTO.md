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
   42 ALWAYS3  teste_completo 577    0.9411    0.9454         0.9222     1.0000           0.8609      1.0000
   42 ALWAYS3 somente_vazadas  17    0.9412       NaN            NaN        NaN              NaN         NaN
   42 ALWAYS3     teste_limpo 560    0.9411    0.9435         0.9222     1.0000           0.8507      1.0000
   42  COMMON  teste_completo 577    0.9324    0.9366         0.9222     1.0000           0.8278      1.0000
   42  COMMON somente_vazadas  17    0.9412       NaN            NaN        NaN              NaN         NaN
   42  COMMON     teste_limpo 560    0.9321    0.9341         0.9222     1.0000           0.8134      1.0000
   42  HYBRID  teste_completo 577    0.9237    0.9318         0.9222     0.9667           0.8344      1.0000
   42  HYBRID somente_vazadas  17    0.9412       NaN            NaN        NaN              NaN         NaN
   42  HYBRID     teste_limpo 560    0.9232    0.9291         0.9222     0.9667           0.8209      1.0000

## Como usar

- `teste_limpo_ids.csv`: reavalie qualquer modelo apenas nessas imagens de teste.
- `grupos_quase_duplicatas.csv`: num split v2, mantenha cada `dup_cluster` inteiro numa unica particao.
- Pares fracos (pHash 3 a 5) tem muitos falsos positivos: revise visualmente antes de usar.
- Semelhanca perceptual nao comprova mesmo paciente; e um controle minimo, nao um ID de paciente.