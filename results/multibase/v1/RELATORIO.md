# COMMON x HYBRID x ALWAYS3 por doenca, com base externa

Cada base e o teste uma vez (as outras treinam e validam). Limiar escolhido SO na validacao.
`fn` e `fp` sao somados em todas as rodadas e sementes; alvo de sensibilidade = 0.95.

## Bases usadas

    task      base  rotuladas  faltando  incertos  usadas  positivos
glaucoma    REFUGE        800         0         0     800         80
glaucoma     ORIGA        650         0         0     650        168
glaucoma     G1020       1020         0         0    1020        296
glaucoma    PAPILA        420         0        68     420         87
     rdr     IDRiD        516         0         0     516        323
     rdr Messidor2       1744         0         4    1744        457
     amd      ADAM       1200        52         0    1148        255

## Acerto e custo no alvo principal

    task        policy  target  test_auc  test_sens  test_spec  fn   fp  n_pos  n_neg  n_folds  n_seeds  ms_median  ms_vs_common
     amd       ALWAYS3   0.950     0.926      0.974      0.461   4  288    153    534        1        3     83.477         1.686
     amd        COMMON   0.950     0.927      0.980      0.463   3  287    153    534        1        3     49.498         1.000
     amd        HYBRID   0.950     0.925      0.974      0.483   4  276    153    534        1        3     47.546         0.961
glaucoma       ALWAYS3   0.950     0.661      0.961      0.114  74 5822   1893   6777        4        3     70.173         1.374
glaucoma ALWAYS3_DISCO   0.950     0.690      0.951      0.138  81 5746   1893   6777        4        3    241.819         4.735
glaucoma        COMMON   0.950     0.654      0.968      0.105  68 5922   1893   6777        4        3     51.066         1.000
glaucoma  COMMON_DISCO   0.950     0.672      0.942      0.147 132 5604   1893   6777        4        3    140.791         2.757
glaucoma        HYBRID   0.950     0.667      0.960      0.100  85 5947   1893   6777        4        3     48.595         0.952
glaucoma  HYBRID_DISCO   0.950     0.679      0.951      0.133  88 5760   1893   6777        4        3    143.774         2.815
     rdr       ALWAYS3   0.950     0.778      0.847      0.379 419 2331   2340   4440        2        3     92.476         1.210
     rdr        COMMON   0.950     0.775      0.763      0.456 639 1870   2340   4440        2        3     76.440         1.000
     rdr        HYBRID   0.950     0.788      0.817      0.396 500 1946   2340   4440        2        3     61.166         0.800

`ms_median` = pre-processamento das tres vistas por imagem nesta maquina (CPU); `ms_vs_common` = custo
relativo ao COMMON. No Raspberry Pi 4 os tempos sao maiores, mas a proporcao costuma se manter;
confirme com `oio.bat raspberry`.

## Todos os pontos de operacao (media)

    task        policy  target  test_auc  test_sens  test_spec   fn   fp  n_pos  n_neg  n_folds  n_seeds
     amd       ALWAYS3   0.900     0.926      0.935      0.728   10  145    153    534        1        3
     amd       ALWAYS3   0.950     0.926      0.974      0.461    4  288    153    534        1        3
     amd       ALWAYS3   0.980     0.926      0.987      0.386    2  328    153    534        1        3
     amd       ALWAYS3   1.000     0.926      0.993      0.234    1  409    153    534        1        3
     amd        COMMON   0.900     0.927      0.935      0.732   10  143    153    534        1        3
     amd        COMMON   0.950     0.927      0.980      0.463    3  287    153    534        1        3
     amd        COMMON   0.980     0.927      0.987      0.399    2  321    153    534        1        3
     amd        COMMON   1.000     0.927      0.987      0.322    2  362    153    534        1        3
     amd        HYBRID   0.900     0.925      0.922      0.747   12  135    153    534        1        3
     amd        HYBRID   0.950     0.925      0.974      0.483    4  276    153    534        1        3
     amd        HYBRID   0.980     0.925      0.987      0.382    2  330    153    534        1        3
     amd        HYBRID   1.000     0.925      0.993      0.292    1  378    153    534        1        3
glaucoma       ALWAYS3   0.900     0.661      0.928      0.189  129 5277   1893   6777        4        3
glaucoma       ALWAYS3   0.950     0.661      0.961      0.114   74 5822   1893   6777        4        3
glaucoma       ALWAYS3   0.980     0.661      0.991      0.042   20 6415   1893   6777        4        3
glaucoma       ALWAYS3   1.000     0.661      0.996      0.022   10 6591   1893   6777        4        3
glaucoma ALWAYS3_DISCO   0.900     0.690      0.866      0.308  274 4594   1893   6777        4        3
glaucoma ALWAYS3_DISCO   0.950     0.690      0.951      0.138   81 5746   1893   6777        4        3
glaucoma ALWAYS3_DISCO   0.980     0.690      0.980      0.069   24 6222   1893   6777        4        3
glaucoma ALWAYS3_DISCO   1.000     0.690      0.993      0.019    7 6616   1893   6777        4        3
glaucoma        COMMON   0.900     0.654      0.932      0.169  144 5429   1893   6777        4        3
glaucoma        COMMON   0.950     0.654      0.968      0.105   68 5922   1893   6777        4        3
glaucoma        COMMON   0.980     0.654      0.994      0.037   12 6459   1893   6777        4        3
glaucoma        COMMON   1.000     0.654      0.997      0.017    6 6632   1893   6777        4        3
glaucoma  COMMON_DISCO   0.900     0.672      0.894      0.262  239 4796   1893   6777        4        3
glaucoma  COMMON_DISCO   0.950     0.672      0.942      0.147  132 5604   1893   6777        4        3
glaucoma  COMMON_DISCO   0.980     0.672      0.981      0.084   25 6093   1893   6777        4        3
glaucoma  COMMON_DISCO   1.000     0.672      0.994      0.035    7 6478   1893   6777        4        3
glaucoma        HYBRID   0.900     0.667      0.937      0.166  131 5481   1893   6777        4        3
glaucoma        HYBRID   0.950     0.667      0.960      0.100   85 5947   1893   6777        4        3
glaucoma        HYBRID   0.980     0.667      0.984      0.051   30 6349   1893   6777        4        3
glaucoma        HYBRID   1.000     0.667      0.988      0.027   24 6544   1893   6777        4        3
glaucoma  HYBRID_DISCO   0.900     0.679      0.887      0.269  217 4818   1893   6777        4        3
glaucoma  HYBRID_DISCO   0.950     0.679      0.951      0.133   88 5760   1893   6777        4        3
glaucoma  HYBRID_DISCO   0.980     0.679      0.979      0.063   26 6291   1893   6777        4        3
glaucoma  HYBRID_DISCO   1.000     0.679      0.997      0.014    3 6658   1893   6777        4        3
     rdr       ALWAYS3   0.900     0.778      0.600      0.634 1090  659   2340   4440        2        3
     rdr       ALWAYS3   0.950     0.778      0.847      0.379  419 2331   2340   4440        2        3
     rdr       ALWAYS3   0.980     0.778      0.922      0.217  214 3220   2340   4440        2        3
     rdr       ALWAYS3   1.000     0.778      0.953      0.093  128 3732   2340   4440        2        3
     rdr        COMMON   0.900     0.775      0.572      0.686 1150  558   2340   4440        2        3
     rdr        COMMON   0.950     0.775      0.763      0.456  639 1870   2340   4440        2        3
     rdr        COMMON   0.980     0.775      0.958      0.135  116 3665   2340   4440        2        3
     rdr        COMMON   1.000     0.775      0.981      0.068   53 3994   2340   4440        2        3
     rdr        HYBRID   0.900     0.788      0.669      0.608  893  981   2340   4440        2        3
     rdr        HYBRID   0.950     0.788      0.817      0.396  500 1946   2340   4440        2        3
     rdr        HYBRID   0.980     0.788      0.927      0.202  200 3132   2340   4440        2        3
     rdr        HYBRID   1.000     0.788      0.995      0.042   14 4252   2340   4440        2        3