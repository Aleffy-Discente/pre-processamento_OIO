# Detector de disco no REFUGE

Acerto = centro a menos de 0,5 DD do centro da mascara (criterio do Experimento 1).
`reliable` = confianca >= 2,5 e campo confiavel. `hit_rate_reliable` mostra se a trava separa bem os erros.

                   group        n  hit_rate  median_dist_dd  reliable_rate  hit_rate_reliable  hit_rate_unreliable  median_radius_error_rel  median_ms
       camera=Canon CR-2  800.000     0.979           0.214          0.999              0.979                1.000                   -0.076    115.421
camera=Zeiss Visucam 500  400.000     0.960           0.171          0.993              0.962                0.667                   -0.040    111.599
              glaucoma=0 1080.000     0.973           0.197          0.996              0.974                0.750                   -0.063    113.919
              glaucoma=1  120.000     0.967           0.128          1.000              0.967                  NaN                   -0.094    115.316
              split=test  400.000     0.978           0.299          0.998              0.977                1.000                   -0.108    116.909
             split=train  400.000     0.960           0.171          0.993              0.962                0.667                   -0.040    111.599
        split=validation  400.000     0.980           0.146          1.000              0.980                  NaN                   -0.041    113.907
                   todas 1200.000     0.973           0.193          0.997              0.973                0.750                   -0.067    114.007

## Calibracao da trava de confianca (so treino e validacao)

 threshold   n  blocked_rate  misses  misses_blocked  hit_rate_kept
     2.500 800         0.004      24               1          0.971
     3.000 800         0.025      24               3          0.973
     3.500 800         0.149      24              15          0.987
     3.800 800         0.249      24              21          0.995
     4.000 800         0.340      24              22          0.996
     4.500 800         0.499      24              23          0.998

Escolha o menor limiar que bloqueia quase todos os erros sem bloquear imagens demais; registre em D11.

`piores_casos.jpg` (local, nao versionar): verde = mascara, vermelho = predito.