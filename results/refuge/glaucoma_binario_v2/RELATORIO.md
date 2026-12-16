# Glaucoma x normal: imagem inteira x recorte do disco

Teste: 16 glaucomas e 144 normais. Limiar escolhido SO na validacao.
Com 16 positivos, cada falso negativo muda a sensibilidade em 6.2 pontos.

## Media das sementes por ponto de operacao

       policy  target  test_sens  test_spec    fn      fp  test_auc  n_seeds
ALWAYS3_DISCO   0.900      0.938      0.616 1.000  55.333     0.926        3
ALWAYS3_DISCO   0.950      0.938      0.549 1.000  65.000     0.926        3
ALWAYS3_DISCO   0.980      0.938      0.549 1.000  65.000     0.926        3
ALWAYS3_DISCO   1.000      0.938      0.549 1.000  65.000     0.926        3
       COMMON   0.900      0.875      0.403 2.000  86.000     0.720        3
       COMMON   0.950      0.917      0.285 1.333 103.000     0.720        3
       COMMON   0.980      0.917      0.285 1.333 103.000     0.720        3
       COMMON   1.000      0.917      0.285 1.333 103.000     0.720        3
 COMMON_DISCO   0.900      0.938      0.600 1.000  57.667     0.921        3
 COMMON_DISCO   0.950      0.938      0.486 1.000  74.000     0.921        3
 COMMON_DISCO   0.980      0.938      0.486 1.000  74.000     0.921        3
 COMMON_DISCO   1.000      0.938      0.486 1.000  74.000     0.921        3

## Alvo principal (0.95) por semente

 seed        policy  threshold  test_sens  test_sens_ci_low  test_sens_ci_high  test_spec  fn  fp  test_auc
   42 ALWAYS3_DISCO      0.062      1.000             1.000              1.000      0.382   0  89     0.933
   42        COMMON      0.180      0.938             0.812              1.000      0.104   1 129     0.688
   42  COMMON_DISCO      0.085      1.000             1.000              1.000      0.326   0  97     0.934
   43 ALWAYS3_DISCO      0.191      0.938             0.812              1.000      0.514   1  70     0.920
   43        COMMON      0.288      0.938             0.812              1.000      0.410   1  85     0.769
   43  COMMON_DISCO      0.192      0.875             0.688              1.000      0.500   2  72     0.899
   44 ALWAYS3_DISCO      0.225      0.875             0.688              1.000      0.750   2  36     0.925
   44        COMMON      0.447      0.875             0.688              1.000      0.340   2  95     0.703
   44  COMMON_DISCO      0.207      0.938             0.812              1.000      0.632   1  53     0.931

`fn` = glaucoma chamado de normal (o erro que nao pode acontecer). `fp` = normal encaminhado.
Se o alvo foi atingido na validacao mas nao no teste, o limiar nao generalizou: relate isso.