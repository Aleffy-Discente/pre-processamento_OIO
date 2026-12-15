# Glaucoma x normal: imagem inteira x recorte do disco

Teste: 40 glaucomas e 360 normais. Limiar escolhido SO na validacao.
Com 40 positivos, cada falso negativo muda a sensibilidade em 2.5 pontos.

## Media das sementes por ponto de operacao

       policy  target  test_sens  test_spec    fn      fp  test_auc  n_seeds
ALWAYS3_DISCO   0.900      0.983      0.063 0.667 337.333     0.732        3
ALWAYS3_DISCO   0.950      0.983      0.025 0.667 351.000     0.732        3
ALWAYS3_DISCO   0.980      1.000      0.002 0.000 359.333     0.732        3
ALWAYS3_DISCO   1.000      1.000      0.002 0.000 359.333     0.732        3
       COMMON   0.900      0.983      0.011 0.667 356.000     0.596        3
       COMMON   0.950      0.992      0.002 0.333 359.333     0.596        3
       COMMON   0.980      1.000      0.000 0.000 360.000     0.596        3
       COMMON   1.000      1.000      0.000 0.000 360.000     0.596        3
 COMMON_DISCO   0.900      0.992      0.009 0.333 356.667     0.740        3
 COMMON_DISCO   0.950      1.000      0.005 0.000 358.333     0.740        3
 COMMON_DISCO   0.980      1.000      0.001 0.000 359.667     0.740        3
 COMMON_DISCO   1.000      1.000      0.001 0.000 359.667     0.740        3

## Alvo principal (0.95) por semente

 seed        policy  threshold  test_sens  test_sens_ci_low  test_sens_ci_high  test_spec  fn  fp  test_auc
   42 ALWAYS3_DISCO      0.182      1.000             1.000              1.000      0.056   0 340     0.774
   42        COMMON      0.149      1.000             1.000              1.000      0.000   0 360     0.581
   42  COMMON_DISCO      0.182      1.000             1.000              1.000      0.011   0 356     0.785
   43 ALWAYS3_DISCO      0.272      1.000             1.000              1.000      0.000   0 360     0.672
   43        COMMON      0.281      0.975             0.925              1.000      0.000   1 360     0.562
   43  COMMON_DISCO      0.240      1.000             1.000              1.000      0.000   0 360     0.664
   44 ALWAYS3_DISCO      0.392      0.950             0.875              1.000      0.019   2 353     0.748
   44        COMMON      0.425      1.000             1.000              1.000      0.006   0 358     0.645
   44  COMMON_DISCO      0.323      1.000             1.000              1.000      0.003   0 359     0.770

`fn` = glaucoma chamado de normal (o erro que nao pode acontecer). `fp` = normal encaminhado.
Se o alvo foi atingido na validacao mas nao no teste, o limiar nao generalizou: relate isso.