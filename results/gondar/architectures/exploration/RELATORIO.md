# Comparacao de arquiteturas OIO+

Originais independentes por arquivo: 100. Variantes sinteticas NAO sao amostras independentes.

## O que as arquiteturas comparam

| Codigo | Fluxo |
| --- | --- |
| GEOMETRY | Campo retiniano e tamanho, sem correcao fotometrica |
| COMMON | Etapa comum adaptativa uma vez, sem perfis |
| HYBRID | Etapa comum adaptativa e perfis ativados por indicadores |
| ALWAYS3 | A mesma etapa comum e tres perfis especificos fixos |
| ALWAYS3_REDUNDANT | Tres execucoes independentes da mesma etapa comum + perfis fixos |
| LEGACY_FIXED | E03 anterior: etapa comum fixa e tres perfis fixos |

HYBRID, ALWAYS3 e COMMON usam a MESMA etapa comum E05.
ALWAYS3 aplica cada perfil quando o FOV e confiavel; se nao for, o codigo sinaliza a impossibilidade.
ALWAYS3_REDUNDANT gera as mesmas saidas de ALWAYS3, repetindo a etapa comum tres vezes.
LEGACY_FIXED reproduz E03 e nao isola o custo especifico.

## Metricas e limites

A medida primaria aqui e o comportamento por degradacao. Nao existe vencedor clinico por SSIM.
Ganho de recuperacao positivo significa reducao do erro RGB; nao implica preservacao de lesoes.
SSIM mede estabilidade relativa a saida limpa da MESMA politica.
Intervalos de confianca reamostram imagens de origem, e nao niveis sinteticos.
PSNR, SSIM e MAE nao justificam descartar tratamentos especificos de modo definitivo.

## Resumo por tipo de degradacao

           policy  profile degradation  level  n_images  alignment_fraction  median_coverage  median_restoration_gain  mean_restoration_gain  median_stability_ssim  median_original_change_mae  fraction_specific_applied
          ALWAYS3      amd        blur      1       100              1.0000           1.0000                  -3.4181                -4.0767                 0.9591                         NaN                     0.9800
          ALWAYS3      amd        blur      2       100              0.9800           1.0000                  -2.9470                -3.5543                 0.9044                         NaN                     0.9800
          ALWAYS3      amd        blur      3       100              0.9800           1.0000                  -2.7076                -3.2151                 0.8607                         NaN                     0.9800
          ALWAYS3      amd    contrast      1       100              1.0000           1.0000                  -4.5443                -4.0420                 0.9509                         NaN                     1.0000
          ALWAYS3      amd    contrast      2       100              1.0000           1.0000                  -0.3907                -0.8685                 0.8564                         NaN                     1.0000
          ALWAYS3      amd    contrast      3       100              1.0000           1.0000                  -0.2917                -0.6290                 0.7836                         NaN                     1.0000
          ALWAYS3      amd        dark      1       100              0.9800           0.9990                   2.1317                 1.9614                 0.9243                         NaN                     0.9800
          ALWAYS3      amd        dark      2       100              0.9800           0.9976                   2.5846                 6.1001                 0.6577                         NaN                     0.9800
          ALWAYS3      amd        dark      3       100              0.9800           0.9955                   1.2671                 2.0240                 0.4098                         NaN                     0.9800
          ALWAYS3      amd       glare      1       100              1.0000           1.0000                  -5.7757                -6.2565                 0.9699                         NaN                     1.0000
          ALWAYS3      amd       glare      2       100              1.0000           1.0000                  -5.5672                -5.7835                 0.9458                         NaN                     1.0000
          ALWAYS3      amd       glare      3       100              1.0000           1.0000                  -4.4772                -4.8094                 0.9060                         NaN                     1.0000
          ALWAYS3      amd       noise      1       100              1.0000           0.9998                  -5.2200                -5.3156                 0.9678                         NaN                     1.0000
          ALWAYS3      amd       noise      2       100              1.0000           0.9998                  -2.6649                -2.9954                 0.8511                         NaN                     1.0000
          ALWAYS3      amd       noise      3       100              1.0000           0.9998                  -1.3829                -1.7831                 0.7052                         NaN                     1.0000
          ALWAYS3      amd    original      0       100              1.0000           1.0000                  -7.7060                -7.9642                 1.0000                      7.7060                     1.0000
          ALWAYS3      amd       shade      1       100              1.0000           0.9993                   0.0114                 0.1508                 0.9659                         NaN                     0.9800
          ALWAYS3      amd       shade      2       100              0.9800           0.9980                   2.2121                 1.8641                 0.8556                         NaN                     0.9800
          ALWAYS3      amd       shade      3       100              0.9800           0.9954                   2.2005                 2.6087                 0.7856                         NaN                     0.9800
          ALWAYS3       dr        blur      1       100              1.0000           1.0000                  -5.2754                -6.1655                 0.9324                         NaN                     0.9800
          ALWAYS3       dr        blur      2       100              0.9800           1.0000                  -4.9249                -5.6936                 0.8296                         NaN                     0.9800
          ALWAYS3       dr        blur      3       100              0.9800           1.0000                  -4.7040                -5.3887                 0.7414                         NaN                     0.9800
          ALWAYS3       dr    contrast      1       100              1.0000           1.0000                  -5.1735                -5.0076                 0.9450                         NaN                     1.0000
          ALWAYS3       dr    contrast      2       100              1.0000           1.0000                   0.0173                -0.3391                 0.8055                         NaN                     1.0000
          ALWAYS3       dr    contrast      3       100              1.0000           1.0000                   0.2317                 0.0756                 0.6898                         NaN                     1.0000
          ALWAYS3       dr        dark      1       100              0.9800           0.9990                   6.7935                 6.7632                 0.9330                         NaN                     0.9800
          ALWAYS3       dr        dark      2       100              0.9800           0.9976                  11.2249                13.2928                 0.6924                         NaN                     0.9800
          ALWAYS3       dr        dark      3       100              0.9800           0.9955                   8.3891                 8.8673                 0.4498                         NaN                     0.9800
          ALWAYS3       dr       glare      1       100              1.0000           1.0000                  -7.7020                -8.6958                 0.9688                         NaN                     1.0000
          ALWAYS3       dr       glare      2       100              1.0000           1.0000                  -7.5141                -8.3931                 0.9418                         NaN                     1.0000
          ALWAYS3       dr       glare      3       100              1.0000           1.0000                  -7.1852                -7.9102                 0.9008                         NaN                     1.0000
          ALWAYS3       dr       noise      1       100              1.0000           0.9998                 -10.0856                -9.5847                 0.9545                         NaN                     1.0000
          ALWAYS3       dr       noise      2       100              1.0000           0.9998                  -8.2378                -8.7035                 0.8222                         NaN                     1.0000
          ALWAYS3       dr       noise      3       100              1.0000           0.9998                  -8.4955                -9.0466                 0.6720                         NaN                     1.0000
          ALWAYS3       dr    original      0       100              1.0000           1.0000                 -11.7092               -11.3726                 1.0000                     11.7092                     1.0000
          ALWAYS3       dr       shade      1       100              1.0000           0.9993                   2.2167                 1.7014                 0.9697                         NaN                     0.9800
          ALWAYS3       dr       shade      2       100              0.9800           0.9980                   6.3559                 6.4831                 0.8755                         NaN                     0.9800
          ALWAYS3       dr       shade      3       100              0.9800           0.9954                   7.4008                 7.9339                 0.8108                         NaN                     0.9800
          ALWAYS3 glaucoma        blur      1       100              1.0000           1.0000                  -1.2817                -1.5557                 0.9490                         NaN                     0.9800
          ALWAYS3 glaucoma        blur      2       100              0.9800           1.0000                  -1.1342                -1.3208                 0.8739                         NaN                     0.9800
          ALWAYS3 glaucoma        blur      3       100              0.9800           1.0000                  -0.9609                -1.1409                 0.8139                         NaN                     0.9800
          ALWAYS3 glaucoma    contrast      1       100              1.0000           1.0000                  -2.5272                -3.4072                 0.9476                         NaN                     1.0000
          ALWAYS3 glaucoma    contrast      2       100              1.0000           1.0000                   0.1488                -0.0454                 0.8354                         NaN                     1.0000
          ALWAYS3 glaucoma    contrast      3       100              1.0000           1.0000                   0.1189                 0.0942                 0.7486                         NaN                     1.0000
          ALWAYS3 glaucoma        dark      1       100              0.9800           0.9990                   2.7310                 3.0513                 0.9212                         NaN                     0.9800
          ALWAYS3 glaucoma        dark      2       100              0.9800           0.9976                   4.5025                 7.7574                 0.6787                         NaN                     0.9800
          ALWAYS3 glaucoma        dark      3       100              0.9800           0.9955                   3.3254                 3.9763                 0.4214                         NaN                     0.9800
          ALWAYS3 glaucoma       glare      1       100              1.0000           1.0000                  -3.0063                -3.4234                 0.9697                         NaN                     1.0000
          ALWAYS3 glaucoma       glare      2       100              1.0000           1.0000                  -2.8940                -3.3058                 0.9448                         NaN                     1.0000
          ALWAYS3 glaucoma       glare      3       100              1.0000           1.0000                  -2.7472                -3.1048                 0.9057                         NaN                     1.0000
          ALWAYS3 glaucoma       noise      1       100              1.0000           0.9998                  -5.2296                -4.7794                 0.9636                         NaN                     1.0000
          ALWAYS3 glaucoma       noise      2       100              1.0000           0.9998                  -1.9984                -3.2004                 0.8459                         NaN                     1.0000
          ALWAYS3 glaucoma       noise      3       100              1.0000           0.9998                  -2.1046                -2.7632                 0.6973                         NaN                     1.0000
          ALWAYS3 glaucoma    original      0       100              1.0000           1.0000                  -7.7421                -7.0634                 1.0000                      7.7421                     1.0000
          ALWAYS3 glaucoma       shade      1       100              1.0000           0.9993                   1.2058                 0.9420                 0.9660                         NaN                     0.9800
          ALWAYS3 glaucoma       shade      2       100              0.9800           0.9980                   2.8083                 2.8231                 0.8601                         NaN                     0.9800
          ALWAYS3 glaucoma       shade      3       100              0.9800           0.9954                   3.4000                 3.7111                 0.7937                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd        blur      1       100              1.0000           1.0000                  -3.4181                -4.0767                 0.9591                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd        blur      2       100              0.9800           1.0000                  -2.9470                -3.5543                 0.9044                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd        blur      3       100              0.9800           1.0000                  -2.7076                -3.2151                 0.8607                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd    contrast      1       100              1.0000           1.0000                  -4.5443                -4.0420                 0.9509                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd    contrast      2       100              1.0000           1.0000                  -0.3907                -0.8685                 0.8564                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd    contrast      3       100              1.0000           1.0000                  -0.2917                -0.6290                 0.7836                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd        dark      1       100              0.9800           0.9990                   2.1317                 1.9614                 0.9243                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd        dark      2       100              0.9800           0.9976                   2.5846                 6.1001                 0.6577                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd        dark      3       100              0.9800           0.9955                   1.2671                 2.0240                 0.4098                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd       glare      1       100              1.0000           1.0000                  -5.7757                -6.2565                 0.9699                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd       glare      2       100              1.0000           1.0000                  -5.5672                -5.7835                 0.9458                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd       glare      3       100              1.0000           1.0000                  -4.4772                -4.8094                 0.9060                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd       noise      1       100              1.0000           0.9998                  -5.2200                -5.3156                 0.9678                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd       noise      2       100              1.0000           0.9998                  -2.6649                -2.9954                 0.8511                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd       noise      3       100              1.0000           0.9998                  -1.3829                -1.7831                 0.7052                         NaN                     1.0000
ALWAYS3_REDUNDANT      amd    original      0       100              1.0000           1.0000                  -7.7060                -7.9642                 1.0000                      7.7060                     1.0000
ALWAYS3_REDUNDANT      amd       shade      1       100              1.0000           0.9993                   0.0114                 0.1508                 0.9659                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd       shade      2       100              0.9800           0.9980                   2.2121                 1.8641                 0.8556                         NaN                     0.9800
ALWAYS3_REDUNDANT      amd       shade      3       100              0.9800           0.9954                   2.2005                 2.6087                 0.7856                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr        blur      1       100              1.0000           1.0000                  -5.2754                -6.1655                 0.9324                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr        blur      2       100              0.9800           1.0000                  -4.9249                -5.6936                 0.8296                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr        blur      3       100              0.9800           1.0000                  -4.7040                -5.3887                 0.7414                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr    contrast      1       100              1.0000           1.0000                  -5.1735                -5.0076                 0.9450                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr    contrast      2       100              1.0000           1.0000                   0.0173                -0.3391                 0.8055                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr    contrast      3       100              1.0000           1.0000                   0.2317                 0.0756                 0.6898                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr        dark      1       100              0.9800           0.9990                   6.7935                 6.7632                 0.9330                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr        dark      2       100              0.9800           0.9976                  11.2249                13.2928                 0.6924                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr        dark      3       100              0.9800           0.9955                   8.3891                 8.8673                 0.4498                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr       glare      1       100              1.0000           1.0000                  -7.7020                -8.6958                 0.9688                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr       glare      2       100              1.0000           1.0000                  -7.5141                -8.3931                 0.9418                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr       glare      3       100              1.0000           1.0000                  -7.1852                -7.9102                 0.9008                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr       noise      1       100              1.0000           0.9998                 -10.0856                -9.5847                 0.9545                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr       noise      2       100              1.0000           0.9998                  -8.2378                -8.7035                 0.8222                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr       noise      3       100              1.0000           0.9998                  -8.4955                -9.0466                 0.6720                         NaN                     1.0000
ALWAYS3_REDUNDANT       dr    original      0       100              1.0000           1.0000                 -11.7092               -11.3726                 1.0000                     11.7092                     1.0000
ALWAYS3_REDUNDANT       dr       shade      1       100              1.0000           0.9993                   2.2167                 1.7014                 0.9697                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr       shade      2       100              0.9800           0.9980                   6.3559                 6.4831                 0.8755                         NaN                     0.9800
ALWAYS3_REDUNDANT       dr       shade      3       100              0.9800           0.9954                   7.4008                 7.9339                 0.8108                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma        blur      1       100              1.0000           1.0000                  -1.2817                -1.5557                 0.9490                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma        blur      2       100              0.9800           1.0000                  -1.1342                -1.3208                 0.8739                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma        blur      3       100              0.9800           1.0000                  -0.9609                -1.1409                 0.8139                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma    contrast      1       100              1.0000           1.0000                  -2.5272                -3.4072                 0.9476                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma    contrast      2       100              1.0000           1.0000                   0.1488                -0.0454                 0.8354                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma    contrast      3       100              1.0000           1.0000                   0.1189                 0.0942                 0.7486                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma        dark      1       100              0.9800           0.9990                   2.7310                 3.0513                 0.9212                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma        dark      2       100              0.9800           0.9976                   4.5025                 7.7574                 0.6787                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma        dark      3       100              0.9800           0.9955                   3.3254                 3.9763                 0.4214                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma       glare      1       100              1.0000           1.0000                  -3.0063                -3.4234                 0.9697                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma       glare      2       100              1.0000           1.0000                  -2.8940                -3.3058                 0.9448                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma       glare      3       100              1.0000           1.0000                  -2.7472                -3.1048                 0.9057                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma       noise      1       100              1.0000           0.9998                  -5.2296                -4.7794                 0.9636                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma       noise      2       100              1.0000           0.9998                  -1.9984                -3.2004                 0.8459                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma       noise      3       100              1.0000           0.9998                  -2.1046                -2.7632                 0.6973                         NaN                     1.0000
ALWAYS3_REDUNDANT glaucoma    original      0       100              1.0000           1.0000                  -7.7421                -7.0634                 1.0000                      7.7421                     1.0000
ALWAYS3_REDUNDANT glaucoma       shade      1       100              1.0000           0.9993                   1.2058                 0.9420                 0.9660                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma       shade      2       100              0.9800           0.9980                   2.8083                 2.8231                 0.8601                         NaN                     0.9800
ALWAYS3_REDUNDANT glaucoma       shade      3       100              0.9800           0.9954                   3.4000                 3.7111                 0.7937                         NaN                     0.9800
           COMMON      amd        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9605                         NaN                     0.0000
           COMMON      amd        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9055                         NaN                     0.0000
           COMMON      amd        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8610                         NaN                     0.0000
           COMMON      amd    contrast      1       100              1.0000           1.0000                  -0.3230                -3.2487                 0.9515                         NaN                     0.0000
           COMMON      amd    contrast      2       100              1.0000           1.0000                   0.0000                -0.2013                 0.8569                         NaN                     0.0000
           COMMON      amd    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7871                         NaN                     0.0000
           COMMON      amd        dark      1       100              0.9800           0.9990                  -0.0284                -0.3294                 0.9125                         NaN                     0.0000
           COMMON      amd        dark      2       100              0.9800           0.9976                   0.0000                 3.9370                 0.6242                         NaN                     0.0000
           COMMON      amd        dark      3       100              0.9800           0.9955                   0.0000                 0.6873                 0.3867                         NaN                     0.0000
           COMMON      amd       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9706                         NaN                     0.0000
           COMMON      amd       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9454                         NaN                     0.0000
           COMMON      amd       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9073                         NaN                     0.0000
           COMMON      amd       noise      1       100              1.0000           0.9998                  -4.1465                -3.2636                 0.9675                         NaN                     0.0000
           COMMON      amd       noise      2       100              1.0000           0.9998                   0.0000                -1.5361                 0.8493                         NaN                     0.0000
           COMMON      amd       noise      3       100              1.0000           0.9998                   0.0000                -0.7621                 0.6955                         NaN                     0.0000
           COMMON      amd    original      0       100              1.0000           1.0000                  -6.6643                -5.0850                 1.0000                      6.6643                     0.0000
           COMMON      amd       shade      1       100              1.0000           0.9993                  -0.1447                -1.3203                 0.9633                         NaN                     0.0000
           COMMON      amd       shade      2       100              0.9800           0.9980                  -0.0254                -0.4784                 0.8441                         NaN                     0.0000
           COMMON      amd       shade      3       100              0.9800           0.9954                  -0.0172                 0.2118                 0.7690                         NaN                     0.0000
           COMMON       dr        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9605                         NaN                     0.0000
           COMMON       dr        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9055                         NaN                     0.0000
           COMMON       dr        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8610                         NaN                     0.0000
           COMMON       dr    contrast      1       100              1.0000           1.0000                  -0.3230                -3.2487                 0.9515                         NaN                     0.0000
           COMMON       dr    contrast      2       100              1.0000           1.0000                   0.0000                -0.2013                 0.8569                         NaN                     0.0000
           COMMON       dr    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7871                         NaN                     0.0000
           COMMON       dr        dark      1       100              0.9800           0.9990                  -0.0284                -0.3294                 0.9125                         NaN                     0.0000
           COMMON       dr        dark      2       100              0.9800           0.9976                   0.0000                 3.9370                 0.6242                         NaN                     0.0000
           COMMON       dr        dark      3       100              0.9800           0.9955                   0.0000                 0.6873                 0.3867                         NaN                     0.0000
           COMMON       dr       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9706                         NaN                     0.0000
           COMMON       dr       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9454                         NaN                     0.0000
           COMMON       dr       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9073                         NaN                     0.0000
           COMMON       dr       noise      1       100              1.0000           0.9998                  -4.1465                -3.2636                 0.9675                         NaN                     0.0000
           COMMON       dr       noise      2       100              1.0000           0.9998                   0.0000                -1.5361                 0.8493                         NaN                     0.0000
           COMMON       dr       noise      3       100              1.0000           0.9998                   0.0000                -0.7621                 0.6955                         NaN                     0.0000
           COMMON       dr    original      0       100              1.0000           1.0000                  -6.6643                -5.0850                 1.0000                      6.6643                     0.0000
           COMMON       dr       shade      1       100              1.0000           0.9993                  -0.1447                -1.3203                 0.9633                         NaN                     0.0000
           COMMON       dr       shade      2       100              0.9800           0.9980                  -0.0254                -0.4784                 0.8441                         NaN                     0.0000
           COMMON       dr       shade      3       100              0.9800           0.9954                  -0.0172                 0.2118                 0.7690                         NaN                     0.0000
           COMMON glaucoma        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9605                         NaN                     0.0000
           COMMON glaucoma        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9055                         NaN                     0.0000
           COMMON glaucoma        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8610                         NaN                     0.0000
           COMMON glaucoma    contrast      1       100              1.0000           1.0000                  -0.3230                -3.2487                 0.9515                         NaN                     0.0000
           COMMON glaucoma    contrast      2       100              1.0000           1.0000                   0.0000                -0.2013                 0.8569                         NaN                     0.0000
           COMMON glaucoma    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7871                         NaN                     0.0000
           COMMON glaucoma        dark      1       100              0.9800           0.9990                  -0.0284                -0.3294                 0.9125                         NaN                     0.0000
           COMMON glaucoma        dark      2       100              0.9800           0.9976                   0.0000                 3.9370                 0.6242                         NaN                     0.0000
           COMMON glaucoma        dark      3       100              0.9800           0.9955                   0.0000                 0.6873                 0.3867                         NaN                     0.0000
           COMMON glaucoma       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9706                         NaN                     0.0000
           COMMON glaucoma       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9454                         NaN                     0.0000
           COMMON glaucoma       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9073                         NaN                     0.0000
           COMMON glaucoma       noise      1       100              1.0000           0.9998                  -4.1465                -3.2636                 0.9675                         NaN                     0.0000
           COMMON glaucoma       noise      2       100              1.0000           0.9998                   0.0000                -1.5361                 0.8493                         NaN                     0.0000
           COMMON glaucoma       noise      3       100              1.0000           0.9998                   0.0000                -0.7621                 0.6955                         NaN                     0.0000
           COMMON glaucoma    original      0       100              1.0000           1.0000                  -6.6643                -5.0850                 1.0000                      6.6643                     0.0000
           COMMON glaucoma       shade      1       100              1.0000           0.9993                  -0.1447                -1.3203                 0.9633                         NaN                     0.0000
           COMMON glaucoma       shade      2       100              0.9800           0.9980                  -0.0254                -0.4784                 0.8441                         NaN                     0.0000
           COMMON glaucoma       shade      3       100              0.9800           0.9954                  -0.0172                 0.2118                 0.7690                         NaN                     0.0000
         GEOMETRY      amd        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9715                         NaN                     0.0000
         GEOMETRY      amd        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9147                         NaN                     0.0000
         GEOMETRY      amd        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8688                         NaN                     0.0000
         GEOMETRY      amd    contrast      1       100              1.0000           1.0000                   0.0000                -0.0121                 0.9512                         NaN                     0.0000
         GEOMETRY      amd    contrast      2       100              1.0000           1.0000                   0.0000                -0.0019                 0.8453                         NaN                     0.0000
         GEOMETRY      amd    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7755                         NaN                     0.0000
         GEOMETRY      amd        dark      1       100              0.9800           0.9990                   0.0000                -0.0110                 0.9126                         NaN                     0.0000
         GEOMETRY      amd        dark      2       100              0.9800           0.9976                   0.0000                -0.0086                 0.6075                         NaN                     0.0000
         GEOMETRY      amd        dark      3       100              0.9800           0.9955                   0.0000                -0.0084                 0.3792                         NaN                     0.0000
         GEOMETRY      amd       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9811                         NaN                     0.0000
         GEOMETRY      amd       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9556                         NaN                     0.0000
         GEOMETRY      amd       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9170                         NaN                     0.0000
         GEOMETRY      amd       noise      1       100              1.0000           0.9998                   0.0000                 0.0687                 0.9701                         NaN                     0.0000
         GEOMETRY      amd       noise      2       100              1.0000           0.9998                   0.0000                 0.2203                 0.8623                         NaN                     0.0000
         GEOMETRY      amd       noise      3       100              1.0000           0.9998                   0.0000                 0.3758                 0.7073                         NaN                     0.0000
         GEOMETRY      amd    original      0       100              1.0000           1.0000                   0.0000                -0.1093                 1.0000                      0.0000                     0.0000
         GEOMETRY      amd       shade      1       100              1.0000           0.9993                   0.0000                -0.0112                 0.9612                         NaN                     0.0000
         GEOMETRY      amd       shade      2       100              0.9800           0.9980                   0.0000                -0.0107                 0.8342                         NaN                     0.0000
         GEOMETRY      amd       shade      3       100              0.9800           0.9954                   0.0000                -0.0127                 0.7535                         NaN                     0.0000
         GEOMETRY       dr        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9715                         NaN                     0.0000
         GEOMETRY       dr        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9147                         NaN                     0.0000
         GEOMETRY       dr        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8688                         NaN                     0.0000
         GEOMETRY       dr    contrast      1       100              1.0000           1.0000                   0.0000                -0.0121                 0.9512                         NaN                     0.0000
         GEOMETRY       dr    contrast      2       100              1.0000           1.0000                   0.0000                -0.0019                 0.8453                         NaN                     0.0000
         GEOMETRY       dr    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7755                         NaN                     0.0000
         GEOMETRY       dr        dark      1       100              0.9800           0.9990                   0.0000                -0.0110                 0.9126                         NaN                     0.0000
         GEOMETRY       dr        dark      2       100              0.9800           0.9976                   0.0000                -0.0086                 0.6075                         NaN                     0.0000
         GEOMETRY       dr        dark      3       100              0.9800           0.9955                   0.0000                -0.0084                 0.3792                         NaN                     0.0000
         GEOMETRY       dr       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9811                         NaN                     0.0000
         GEOMETRY       dr       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9556                         NaN                     0.0000
         GEOMETRY       dr       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9170                         NaN                     0.0000
         GEOMETRY       dr       noise      1       100              1.0000           0.9998                   0.0000                 0.0687                 0.9701                         NaN                     0.0000
         GEOMETRY       dr       noise      2       100              1.0000           0.9998                   0.0000                 0.2203                 0.8623                         NaN                     0.0000
         GEOMETRY       dr       noise      3       100              1.0000           0.9998                   0.0000                 0.3758                 0.7073                         NaN                     0.0000
         GEOMETRY       dr    original      0       100              1.0000           1.0000                   0.0000                -0.1093                 1.0000                      0.0000                     0.0000
         GEOMETRY       dr       shade      1       100              1.0000           0.9993                   0.0000                -0.0112                 0.9612                         NaN                     0.0000
         GEOMETRY       dr       shade      2       100              0.9800           0.9980                   0.0000                -0.0107                 0.8342                         NaN                     0.0000
         GEOMETRY       dr       shade      3       100              0.9800           0.9954                   0.0000                -0.0127                 0.7535                         NaN                     0.0000
         GEOMETRY glaucoma        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9715                         NaN                     0.0000
         GEOMETRY glaucoma        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9147                         NaN                     0.0000
         GEOMETRY glaucoma        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8688                         NaN                     0.0000
         GEOMETRY glaucoma    contrast      1       100              1.0000           1.0000                   0.0000                -0.0121                 0.9512                         NaN                     0.0000
         GEOMETRY glaucoma    contrast      2       100              1.0000           1.0000                   0.0000                -0.0019                 0.8453                         NaN                     0.0000
         GEOMETRY glaucoma    contrast      3       100              1.0000           1.0000                   0.0000                 0.0016                 0.7755                         NaN                     0.0000
         GEOMETRY glaucoma        dark      1       100              0.9800           0.9990                   0.0000                -0.0110                 0.9126                         NaN                     0.0000
         GEOMETRY glaucoma        dark      2       100              0.9800           0.9976                   0.0000                -0.0086                 0.6075                         NaN                     0.0000
         GEOMETRY glaucoma        dark      3       100              0.9800           0.9955                   0.0000                -0.0084                 0.3792                         NaN                     0.0000
         GEOMETRY glaucoma       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9811                         NaN                     0.0000
         GEOMETRY glaucoma       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9556                         NaN                     0.0000
         GEOMETRY glaucoma       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9170                         NaN                     0.0000
         GEOMETRY glaucoma       noise      1       100              1.0000           0.9998                   0.0000                 0.0687                 0.9701                         NaN                     0.0000
         GEOMETRY glaucoma       noise      2       100              1.0000           0.9998                   0.0000                 0.2203                 0.8623                         NaN                     0.0000
         GEOMETRY glaucoma       noise      3       100              1.0000           0.9998                   0.0000                 0.3758                 0.7073                         NaN                     0.0000
         GEOMETRY glaucoma    original      0       100              1.0000           1.0000                   0.0000                -0.1093                 1.0000                      0.0000                     0.0000
         GEOMETRY glaucoma       shade      1       100              1.0000           0.9993                   0.0000                -0.0112                 0.9612                         NaN                     0.0000
         GEOMETRY glaucoma       shade      2       100              0.9800           0.9980                   0.0000                -0.0107                 0.8342                         NaN                     0.0000
         GEOMETRY glaucoma       shade      3       100              0.9800           0.9954                   0.0000                -0.0127                 0.7535                         NaN                     0.0000
           HYBRID      amd        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9580                         NaN                     0.0000
           HYBRID      amd        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.9020                         NaN                     0.0000
           HYBRID      amd        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8595                         NaN                     0.0000
           HYBRID      amd    contrast      1       100              1.0000           1.0000                  -1.3187                -3.4194                 0.9509                         NaN                     0.5600
           HYBRID      amd    contrast      2       100              1.0000           1.0000                   0.0000                -0.3662                 0.8554                         NaN                     0.3200
           HYBRID      amd    contrast      3       100              1.0000           1.0000                   0.0000                 0.0127                 0.7803                         NaN                     0.0200
           HYBRID      amd        dark      1       100              0.9800           0.9990                   0.0000                 0.6767                 0.9170                         NaN                     0.5300
           HYBRID      amd        dark      2       100              0.9800           0.9976                   0.0000                 4.7553                 0.6264                         NaN                     0.3700
           HYBRID      amd        dark      3       100              0.9800           0.9955                   0.0000                 0.8259                 0.3894                         NaN                     0.0700
           HYBRID      amd       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9677                         NaN                     0.0000
           HYBRID      amd       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9430                         NaN                     0.0000
           HYBRID      amd       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9060                         NaN                     0.0000
           HYBRID      amd       noise      1       100              1.0000           0.9998                  -3.9739                -3.4639                 0.9670                         NaN                     0.5700
           HYBRID      amd       noise      2       100              1.0000           0.9998                  -0.3620                -1.8460                 0.8470                         NaN                     0.5000
           HYBRID      amd       noise      3       100              1.0000           0.9998                   0.0000                -1.0274                 0.6953                         NaN                     0.4000
           HYBRID      amd    original      0       100              1.0000           1.0000                  -6.5032                -5.3175                 1.0000                      6.5032                     0.5600
           HYBRID      amd       shade      1       100              1.0000           0.9993                  -0.0204                -0.7177                 0.9652                         NaN                     0.5500
           HYBRID      amd       shade      2       100              0.9800           0.9980                   0.0000                 0.5757                 0.8534                         NaN                     0.5300
           HYBRID      amd       shade      3       100              0.9800           0.9954                   0.0000                 1.3254                 0.7775                         NaN                     0.5200
           HYBRID       dr        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9573                         NaN                     0.0000
           HYBRID       dr        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.8989                         NaN                     0.0000
           HYBRID       dr        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8493                         NaN                     0.0000
           HYBRID       dr    contrast      1       100              1.0000           1.0000                  -4.2594                -3.7266                 0.9437                         NaN                     0.5100
           HYBRID       dr    contrast      2       100              1.0000           1.0000                   0.0000                 0.0119                 0.8674                         NaN                     0.3200
           HYBRID       dr    contrast      3       100              1.0000           1.0000                   0.0000                 0.0294                 0.7780                         NaN                     0.0200
           HYBRID       dr        dark      1       100              0.9800           0.9990                   0.0000                 2.8991                 0.9159                         NaN                     0.4500
           HYBRID       dr        dark      2       100              0.9800           0.9976                   0.0000                 7.3958                 0.6276                         NaN                     0.3700
           HYBRID       dr        dark      3       100              0.9800           0.9955                   0.0000                 1.3420                 0.3847                         NaN                     0.0700
           HYBRID       dr       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9689                         NaN                     0.0000
           HYBRID       dr       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9436                         NaN                     0.0000
           HYBRID       dr       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9016                         NaN                     0.0000
           HYBRID       dr       noise      1       100              1.0000           0.9998                  -5.1039                -4.2516                 0.9650                         NaN                     0.1600
           HYBRID       dr       noise      2       100              1.0000           0.9998                  -1.2902                -2.8911                 0.8258                         NaN                     0.2000
           HYBRID       dr       noise      3       100              1.0000           0.9998                   0.0000                -1.7751                 0.6752                         NaN                     0.1500
           HYBRID       dr    original      0       100              1.0000           1.0000                  -7.4283                -5.8848                 1.0000                      7.4283                     0.1500
           HYBRID       dr       shade      1       100              1.0000           0.9993                  -0.0204                -0.6893                 0.9632                         NaN                     0.2600
           HYBRID       dr       shade      2       100              0.9800           0.9980                   0.0000                 1.0531                 0.8490                         NaN                     0.2500
           HYBRID       dr       shade      3       100              0.9800           0.9954                   0.0000                 1.6175                 0.7749                         NaN                     0.2100
           HYBRID glaucoma        blur      1       100              1.0000           1.0000                   0.0000                -0.0083                 0.9573                         NaN                     0.0000
           HYBRID glaucoma        blur      2       100              0.9800           1.0000                   0.0000                -0.0044                 0.8989                         NaN                     0.0000
           HYBRID glaucoma        blur      3       100              0.9800           1.0000                   0.0000                -0.0037                 0.8499                         NaN                     0.0000
           HYBRID glaucoma    contrast      1       100              1.0000           1.0000                  -2.0482                -3.1836                 0.9584                         NaN                     0.5100
           HYBRID glaucoma    contrast      2       100              1.0000           1.0000                   0.0000                -0.0696                 0.8650                         NaN                     0.3200
           HYBRID glaucoma    contrast      3       100              1.0000           1.0000                   0.0000                 0.0140                 0.7784                         NaN                     0.0200
           HYBRID glaucoma        dark      1       100              0.9800           0.9990                   0.0000                 1.1452                 0.9174                         NaN                     0.4500
           HYBRID glaucoma        dark      2       100              0.9800           0.9976                   0.0000                 5.2935                 0.6276                         NaN                     0.3700
           HYBRID glaucoma        dark      3       100              0.9800           0.9955                   0.0000                 0.9431                 0.3847                         NaN                     0.0700
           HYBRID glaucoma       glare      1       100              1.0000           1.0000                   0.0000                -0.1074                 0.9689                         NaN                     0.0000
           HYBRID glaucoma       glare      2       100              1.0000           1.0000                   0.0000                -0.1034                 0.9436                         NaN                     0.0000
           HYBRID glaucoma       glare      3       100              1.0000           1.0000                   0.0000                -0.0961                 0.9024                         NaN                     0.0000
           HYBRID glaucoma       noise      1       100              1.0000           0.9998                  -4.7793                -3.4572                 0.9660                         NaN                     0.1600
           HYBRID glaucoma       noise      2       100              1.0000           0.9998                  -0.7618                -1.8503                 0.8464                         NaN                     0.2000
           HYBRID glaucoma       noise      3       100              1.0000           0.9998                   0.0000                -1.0102                 0.6988                         NaN                     0.1500
           HYBRID glaucoma    original      0       100              1.0000           1.0000                  -7.2264                -5.2404                 1.0000                      7.2264                     0.1500
           HYBRID glaucoma       shade      1       100              1.0000           0.9993                  -0.0302                -0.8202                 0.9642                         NaN                     0.2600
           HYBRID glaucoma       shade      2       100              0.9800           0.9980                   0.0000                 0.2533                 0.8491                         NaN                     0.2500
           HYBRID glaucoma       shade      3       100              0.9800           0.9954                   0.0000                 0.8545                 0.7749                         NaN                     0.2100
     LEGACY_FIXED      amd        blur      1       100              1.0000           1.0000                  -6.7348                -6.8602                 0.9688                         NaN                     0.9800
     LEGACY_FIXED      amd        blur      2       100              0.9800           1.0000                  -6.0569                -6.2419                 0.9120                         NaN                     0.9800
     LEGACY_FIXED      amd        blur      3       100              0.9800           1.0000                  -5.5230                -5.7639                 0.8614                         NaN                     0.9800
     LEGACY_FIXED      amd    contrast      1       100              1.0000           1.0000                  -5.9878                -6.3212                 0.9517                         NaN                     1.0000
     LEGACY_FIXED      amd    contrast      2       100              1.0000           1.0000                  -3.7329                -3.7902                 0.8533                         NaN                     1.0000
     LEGACY_FIXED      amd    contrast      3       100              1.0000           1.0000                  -2.5216                -2.5592                 0.7854                         NaN                     1.0000
     LEGACY_FIXED      amd        dark      1       100              0.9800           0.9990                   4.9604                 4.7271                 0.9296                         NaN                     0.9800
     LEGACY_FIXED      amd        dark      2       100              0.9800           0.9976                   4.6212                 4.5813                 0.6618                         NaN                     0.9800
     LEGACY_FIXED      amd        dark      3       100              0.9800           0.9955                   3.3851                 3.3525                 0.4306                         NaN                     0.9800
     LEGACY_FIXED      amd       glare      1       100              1.0000           1.0000                  -8.8141                -9.1346                 0.9796                         NaN                     1.0000
     LEGACY_FIXED      amd       glare      2       100              1.0000           1.0000                  -7.5947                -7.9107                 0.9536                         NaN                     1.0000
     LEGACY_FIXED      amd       glare      3       100              1.0000           1.0000                  -5.5220                -5.4204                 0.9145                         NaN                     1.0000
     LEGACY_FIXED      amd       noise      1       100              1.0000           0.9998                  -6.3914                -6.7403                 0.9666                         NaN                     1.0000
     LEGACY_FIXED      amd       noise      2       100              1.0000           0.9998                  -4.5835                -4.6811                 0.8523                         NaN                     1.0000
     LEGACY_FIXED      amd       noise      3       100              1.0000           0.9998                  -3.4586                -3.4663                 0.7011                         NaN                     1.0000
     LEGACY_FIXED      amd    original      0       100              1.0000           1.0000                  -9.1742                -9.5240                 1.0000                      9.1742                     1.0000
     LEGACY_FIXED      amd       shade      1       100              1.0000           0.9993                   1.9029                 1.9164                 0.9696                         NaN                     0.9800
     LEGACY_FIXED      amd       shade      2       100              0.9800           0.9980                   3.9789                 3.8510                 0.8661                         NaN                     0.9800
     LEGACY_FIXED      amd       shade      3       100              0.9800           0.9954                   3.7143                 3.8042                 0.7921                         NaN                     0.9800
     LEGACY_FIXED       dr        blur      1       100              1.0000           1.0000                 -10.5743               -10.6705                 0.9414                         NaN                     0.9800
     LEGACY_FIXED       dr        blur      2       100              0.9800           1.0000                 -10.3268               -10.1899                 0.8355                         NaN                     0.9800
     LEGACY_FIXED       dr        blur      3       100              0.9800           1.0000                  -9.9436                -9.8312                 0.7474                         NaN                     0.9800
     LEGACY_FIXED       dr    contrast      1       100              1.0000           1.0000                  -8.0174                -8.0606                 0.9442                         NaN                     1.0000
     LEGACY_FIXED       dr    contrast      2       100              1.0000           1.0000                  -4.2387                -4.1797                 0.8028                         NaN                     1.0000
     LEGACY_FIXED       dr    contrast      3       100              1.0000           1.0000                  -2.7461                -2.7251                 0.6816                         NaN                     1.0000
     LEGACY_FIXED       dr        dark      1       100              0.9800           0.9990                   9.1609                 8.3317                 0.9370                         NaN                     0.9800
     LEGACY_FIXED       dr        dark      2       100              0.9800           0.9976                  11.9214                11.7185                 0.6896                         NaN                     0.9800
     LEGACY_FIXED       dr        dark      3       100              0.9800           0.9955                  10.3197                10.0563                 0.4629                         NaN                     0.9800
     LEGACY_FIXED       dr       glare      1       100              1.0000           1.0000                 -13.5849               -13.6679                 0.9777                         NaN                     1.0000
     LEGACY_FIXED       dr       glare      2       100              1.0000           1.0000                 -12.4259               -12.6657                 0.9491                         NaN                     1.0000
     LEGACY_FIXED       dr       glare      3       100              1.0000           1.0000                 -10.4902               -10.5090                 0.9055                         NaN                     1.0000
     LEGACY_FIXED       dr       noise      1       100              1.0000           0.9998                 -11.9682               -11.9963                 0.9542                         NaN                     1.0000
     LEGACY_FIXED       dr       noise      2       100              1.0000           0.9998                 -11.1667               -11.3435                 0.8196                         NaN                     1.0000
     LEGACY_FIXED       dr       noise      3       100              1.0000           0.9998                 -11.5712               -11.5265                 0.6626                         NaN                     1.0000
     LEGACY_FIXED       dr    original      0       100              1.0000           1.0000                 -13.9508               -13.9000                 1.0000                     13.9508                     1.0000
     LEGACY_FIXED       dr       shade      1       100              1.0000           0.9993                   2.9427                 1.9473                 0.9722                         NaN                     0.9800
     LEGACY_FIXED       dr       shade      2       100              0.9800           0.9980                   8.4203                 8.0897                 0.8860                         NaN                     0.9800
     LEGACY_FIXED       dr       shade      3       100              0.9800           0.9954                   9.3403                 9.1882                 0.8215                         NaN                     0.9800
     LEGACY_FIXED glaucoma        blur      1       100              1.0000           1.0000                  -7.7513                -7.4982                 0.9572                         NaN                     0.9800
     LEGACY_FIXED glaucoma        blur      2       100              0.9800           1.0000                  -7.1457                -7.0328                 0.8813                         NaN                     0.9800
     LEGACY_FIXED glaucoma        blur      3       100              0.9800           1.0000                  -6.6129                -6.6321                 0.8180                         NaN                     0.9800
     LEGACY_FIXED glaucoma    contrast      1       100              1.0000           1.0000                  -6.5995                -6.5015                 0.9479                         NaN                     1.0000
     LEGACY_FIXED glaucoma    contrast      2       100              1.0000           1.0000                  -3.6524                -3.6315                 0.8345                         NaN                     1.0000
     LEGACY_FIXED glaucoma    contrast      3       100              1.0000           1.0000                  -2.4334                -2.3723                 0.7476                         NaN                     1.0000
     LEGACY_FIXED glaucoma        dark      1       100              0.9800           0.9990                   5.9086                 5.7756                 0.9270                         NaN                     0.9800
     LEGACY_FIXED glaucoma        dark      2       100              0.9800           0.9976                   6.2746                 6.1828                 0.6582                         NaN                     0.9800
     LEGACY_FIXED glaucoma        dark      3       100              0.9800           0.9955                   5.2073                 5.1974                 0.4358                         NaN                     0.9800
     LEGACY_FIXED glaucoma       glare      1       100              1.0000           1.0000                 -10.2236               -10.0700                 0.9781                         NaN                     1.0000
     LEGACY_FIXED glaucoma       glare      2       100              1.0000           1.0000                  -9.0528                -9.0870                 0.9513                         NaN                     1.0000
     LEGACY_FIXED glaucoma       glare      3       100              1.0000           1.0000                  -7.1974                -7.0920                 0.9132                         NaN                     1.0000
     LEGACY_FIXED glaucoma       noise      1       100              1.0000           0.9998                  -7.8629                -7.7263                 0.9623                         NaN                     1.0000
     LEGACY_FIXED glaucoma       noise      2       100              1.0000           0.9998                  -6.3131                -6.1501                 0.8447                         NaN                     1.0000
     LEGACY_FIXED glaucoma       noise      3       100              1.0000           0.9998                  -5.7261                -5.4030                 0.6895                         NaN                     1.0000
     LEGACY_FIXED glaucoma    original      0       100              1.0000           1.0000                 -10.3814               -10.3009                 1.0000                     10.3934                     1.0000
     LEGACY_FIXED glaucoma       shade      1       100              1.0000           0.9993                   2.6192                 2.4085                 0.9689                         NaN                     0.9800
     LEGACY_FIXED glaucoma       shade      2       100              0.9800           0.9980                   4.9133                 4.8180                 0.8720                         NaN                     0.9800
     LEGACY_FIXED glaucoma       shade      3       100              0.9800           0.9954                   4.8914                 4.9634                 0.8049                         NaN                     0.9800

## Diferencas pareadas e intervalos de confianca

policy_a          policy_b  profile degradation     indicator  n_images  mean_delta  ci95_low  ci95_high
  HYBRID           ALWAYS3      amd        blur     mean_gain       100      3.5649    3.1981     3.9251
  HYBRID           ALWAYS3      amd        blur     mean_ssim       100     -0.0014   -0.0022    -0.0005
  HYBRID           ALWAYS3      amd        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd        blur  mean_applied       100     -0.9800   -1.0000    -0.9500
  HYBRID           ALWAYS3      amd    contrast     mean_gain       100      0.5889    0.3844     0.8061
  HYBRID           ALWAYS3      amd    contrast     mean_ssim       100     -0.0009   -0.0016    -0.0002
  HYBRID           ALWAYS3      amd    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd    contrast  mean_applied       100     -0.7000   -0.7551    -0.6433
  HYBRID           ALWAYS3      amd        dark     mean_gain        98     -1.2759   -1.4369    -1.1154
  HYBRID           ALWAYS3      amd        dark     mean_ssim        98     -0.0114   -0.0143    -0.0081
  HYBRID           ALWAYS3      amd        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd        dark  mean_applied       100     -0.6567   -0.7335    -0.5767
  HYBRID           ALWAYS3      amd       glare     mean_gain       100      5.5141    5.1968     5.8724
  HYBRID           ALWAYS3      amd       glare     mean_ssim       100     -0.0021   -0.0026    -0.0017
  HYBRID           ALWAYS3      amd       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd       glare  mean_applied       100     -1.0000   -1.0000    -1.0000
  HYBRID           ALWAYS3      amd       noise     mean_gain       100      1.2523    1.0144     1.5037
  HYBRID           ALWAYS3      amd       noise     mean_ssim       100     -0.0035   -0.0046    -0.0023
  HYBRID           ALWAYS3      amd       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd       noise  mean_applied       100     -0.5100   -0.5618    -0.4616
  HYBRID           ALWAYS3      amd       shade     mean_gain       100     -1.1295   -1.4360    -0.8248
  HYBRID           ALWAYS3      amd       shade     mean_ssim       100     -0.0038   -0.0057    -0.0020
  HYBRID           ALWAYS3      amd       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3      amd       shade  mean_applied       100     -0.4467   -0.5400    -0.3483
  HYBRID           ALWAYS3       dr        blur     mean_gain       100      5.6700    5.2237     6.2243
  HYBRID           ALWAYS3       dr        blur     mean_ssim       100      0.0418    0.0252     0.0591
  HYBRID           ALWAYS3       dr        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr        blur  mean_applied       100     -0.9800   -1.0000    -0.9500
  HYBRID           ALWAYS3       dr    contrast     mean_gain       100      0.5286    0.3026     0.7817
  HYBRID           ALWAYS3       dr    contrast     mean_ssim       100      0.0310    0.0189     0.0413
  HYBRID           ALWAYS3       dr    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr    contrast  mean_applied       100     -0.7167   -0.7767    -0.6583
  HYBRID           ALWAYS3       dr        dark     mean_gain        98     -5.7622   -6.4206    -5.1464
  HYBRID           ALWAYS3       dr        dark     mean_ssim        98     -0.0411   -0.0535    -0.0297
  HYBRID           ALWAYS3       dr        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr        dark  mean_applied       100     -0.6833   -0.7500    -0.6133
  HYBRID           ALWAYS3       dr       glare     mean_gain       100      8.2307    7.6811     8.7098
  HYBRID           ALWAYS3       dr       glare     mean_ssim       100     -0.0204   -0.0332    -0.0079
  HYBRID           ALWAYS3       dr       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr       glare  mean_applied       100     -1.0000   -1.0000    -1.0000
  HYBRID           ALWAYS3       dr       noise     mean_gain       100      6.1390    5.6287     6.6239
  HYBRID           ALWAYS3       dr       noise     mean_ssim       100     -0.0105   -0.0219    -0.0011
  HYBRID           ALWAYS3       dr       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr       noise  mean_applied       100     -0.8300   -0.8751    -0.7733
  HYBRID           ALWAYS3       dr       shade     mean_gain       100     -4.6341   -5.2213    -3.9655
  HYBRID           ALWAYS3       dr       shade     mean_ssim       100     -0.0303   -0.0401    -0.0191
  HYBRID           ALWAYS3       dr       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3       dr       shade  mean_applied       100     -0.7400   -0.8300    -0.6533
  HYBRID           ALWAYS3 glaucoma        blur     mean_gain       100      1.3174    1.1624     1.4743
  HYBRID           ALWAYS3 glaucoma        blur     mean_ssim       100      0.0183    0.0114     0.0244
  HYBRID           ALWAYS3 glaucoma        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma        blur  mean_applied       100     -0.9800   -1.0000    -0.9500
  HYBRID           ALWAYS3 glaucoma    contrast     mean_gain       100      0.0397   -0.0355     0.1157
  HYBRID           ALWAYS3 glaucoma    contrast     mean_ssim       100      0.0167    0.0118     0.0212
  HYBRID           ALWAYS3 glaucoma    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma    contrast  mean_applied       100     -0.7167   -0.7651    -0.6649
  HYBRID           ALWAYS3 glaucoma        dark     mean_gain        98     -2.4677   -2.7392    -2.1767
  HYBRID           ALWAYS3 glaucoma        dark     mean_ssim        98     -0.0219   -0.0292    -0.0152
  HYBRID           ALWAYS3 glaucoma        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma        dark  mean_applied       100     -0.6833   -0.7484    -0.6149
  HYBRID           ALWAYS3 glaucoma       glare     mean_gain       100      3.1757    2.9323     3.3983
  HYBRID           ALWAYS3 glaucoma       glare     mean_ssim       100     -0.0046   -0.0097    -0.0009
  HYBRID           ALWAYS3 glaucoma       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma       glare  mean_applied       100     -1.0000   -1.0000    -1.0000
  HYBRID           ALWAYS3 glaucoma       noise     mean_gain       100      1.4751    1.3606     1.5871
  HYBRID           ALWAYS3 glaucoma       noise     mean_ssim       100     -0.0034   -0.0061    -0.0006
  HYBRID           ALWAYS3 glaucoma       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma       noise  mean_applied       100     -0.8300   -0.8800    -0.7782
  HYBRID           ALWAYS3 glaucoma       shade     mean_gain       100     -2.3600   -2.6481    -2.0448
  HYBRID           ALWAYS3 glaucoma       shade     mean_ssim       100     -0.0122   -0.0167    -0.0083
  HYBRID           ALWAYS3 glaucoma       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID           ALWAYS3 glaucoma       shade  mean_applied       100     -0.7400   -0.8151    -0.6583
  HYBRID            COMMON      amd        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd        blur     mean_ssim       100     -0.0023   -0.0030    -0.0016
  HYBRID            COMMON      amd        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd    contrast     mean_gain       100     -0.1082   -0.1951    -0.0431
  HYBRID            COMMON      amd    contrast     mean_ssim       100     -0.0021   -0.0030    -0.0014
  HYBRID            COMMON      amd    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd    contrast  mean_applied       100      0.3000    0.2400     0.3533
  HYBRID            COMMON      amd        dark     mean_gain        98      0.6544    0.4949     0.8237
  HYBRID            COMMON      amd        dark     mean_ssim        98      0.0049    0.0026     0.0073
  HYBRID            COMMON      amd        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd        dark  mean_applied       100      0.3233    0.2600     0.3902
  HYBRID            COMMON      amd       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd       glare     mean_ssim       100     -0.0019   -0.0022    -0.0016
  HYBRID            COMMON      amd       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd       noise     mean_gain       100     -0.2585   -0.3760    -0.1375
  HYBRID            COMMON      amd       noise     mean_ssim       100     -0.0030   -0.0042    -0.0017
  HYBRID            COMMON      amd       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd       noise  mean_applied       100      0.4900    0.4333     0.5384
  HYBRID            COMMON      amd       shade     mean_gain       100      0.9090    0.6819     1.1382
  HYBRID            COMMON      amd       shade     mean_ssim       100      0.0044    0.0029     0.0063
  HYBRID            COMMON      amd       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON      amd       shade  mean_applied       100      0.5333    0.4433     0.6367
  HYBRID            COMMON       dr        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr        blur     mean_ssim       100     -0.0341   -0.0498    -0.0184
  HYBRID            COMMON       dr        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr    contrast     mean_gain       100     -0.0789   -0.1935     0.0222
  HYBRID            COMMON       dr    contrast     mean_ssim       100     -0.0189   -0.0318    -0.0068
  HYBRID            COMMON       dr    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr    contrast  mean_applied       100      0.2833    0.2316     0.3517
  HYBRID            COMMON       dr        dark     mean_gain        98      2.4473    1.8750     3.0146
  HYBRID            COMMON       dr        dark     mean_ssim        98      0.0011   -0.0098     0.0106
  HYBRID            COMMON       dr        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr        dark  mean_applied       100      0.2967    0.2367     0.3602
  HYBRID            COMMON       dr       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr       glare     mean_ssim       100     -0.0254   -0.0388    -0.0126
  HYBRID            COMMON       dr       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr       noise     mean_gain       100     -1.1187   -1.4712    -0.7754
  HYBRID            COMMON       dr       noise     mean_ssim       100     -0.0297   -0.0388    -0.0211
  HYBRID            COMMON       dr       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr       noise  mean_applied       100      0.1700    0.1182     0.2200
  HYBRID            COMMON       dr       shade     mean_gain       100      1.1698    0.6969     1.7106
  HYBRID            COMMON       dr       shade     mean_ssim       100     -0.0097   -0.0204    -0.0008
  HYBRID            COMMON       dr       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON       dr       shade  mean_applied       100      0.2400    0.1616     0.3184
  HYBRID            COMMON glaucoma        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma        blur     mean_ssim       100     -0.0110   -0.0174    -0.0057
  HYBRID            COMMON glaucoma        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma    contrast     mean_gain       100      0.0698    0.0300     0.1141
  HYBRID            COMMON glaucoma    contrast     mean_ssim       100     -0.0028   -0.0063     0.0016
  HYBRID            COMMON glaucoma    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma    contrast  mean_applied       100      0.2833    0.2300     0.3435
  HYBRID            COMMON glaucoma        dark     mean_gain        98      1.0290    0.8033     1.2447
  HYBRID            COMMON glaucoma        dark     mean_ssim        98      0.0043   -0.0011     0.0092
  HYBRID            COMMON glaucoma        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma        dark  mean_applied       100      0.2967    0.2316     0.3567
  HYBRID            COMMON glaucoma       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma       glare     mean_ssim       100     -0.0064   -0.0105    -0.0027
  HYBRID            COMMON glaucoma       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma       noise     mean_gain       100     -0.2520   -0.3273    -0.1682
  HYBRID            COMMON glaucoma       noise     mean_ssim       100     -0.0063   -0.0090    -0.0042
  HYBRID            COMMON glaucoma       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma       noise  mean_applied       100      0.1700    0.1233     0.2233
  HYBRID            COMMON glaucoma       shade     mean_gain       100      0.6157    0.3863     0.8418
  HYBRID            COMMON glaucoma       shade     mean_ssim       100      0.0001   -0.0037     0.0041
  HYBRID            COMMON glaucoma       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID            COMMON glaucoma       shade  mean_applied       100      0.2400    0.1633     0.3233
 ALWAYS3            COMMON      amd        blur     mean_gain       100     -3.5649   -3.9680    -3.2052
 ALWAYS3            COMMON      amd        blur     mean_ssim       100     -0.0009   -0.0017    -0.0001
 ALWAYS3            COMMON      amd        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd        blur  mean_applied       100      0.9800    0.9400     1.0000
 ALWAYS3            COMMON      amd    contrast     mean_gain       100     -0.6970   -0.9712    -0.4613
 ALWAYS3            COMMON      amd    contrast     mean_ssim       100     -0.0012   -0.0020    -0.0004
 ALWAYS3            COMMON      amd    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd    contrast  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON      amd        dark     mean_gain        98      1.9302    1.8051     2.0466
 ALWAYS3            COMMON      amd        dark     mean_ssim        98      0.0162    0.0122     0.0200
 ALWAYS3            COMMON      amd        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd        dark  mean_applied       100      0.9800    0.9400     1.0000
 ALWAYS3            COMMON      amd       glare     mean_gain       100     -5.5141   -5.8731    -5.1485
 ALWAYS3            COMMON      amd       glare     mean_ssim       100      0.0002   -0.0001     0.0005
 ALWAYS3            COMMON      amd       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd       glare  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON      amd       noise     mean_gain       100     -1.5108   -1.7865    -1.2421
 ALWAYS3            COMMON      amd       noise     mean_ssim       100      0.0005   -0.0013     0.0023
 ALWAYS3            COMMON      amd       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd       noise  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON      amd       shade     mean_gain       100      2.0386    1.7379     2.2852
 ALWAYS3            COMMON      amd       shade     mean_ssim       100      0.0082    0.0059     0.0101
 ALWAYS3            COMMON      amd       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON      amd       shade  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON       dr        blur     mean_gain       100     -5.6700   -6.1237    -5.2495
 ALWAYS3            COMMON       dr        blur     mean_ssim       100     -0.0759   -0.0805    -0.0712
 ALWAYS3            COMMON       dr        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr        blur  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON       dr    contrast     mean_gain       100     -0.6076   -0.8918    -0.3072
 ALWAYS3            COMMON       dr    contrast     mean_ssim       100     -0.0500   -0.0535    -0.0455
 ALWAYS3            COMMON       dr    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr    contrast  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON       dr        dark     mean_gain        98      8.2095    7.7494     8.6123
 ALWAYS3            COMMON       dr        dark     mean_ssim        98      0.0422    0.0388     0.0465
 ALWAYS3            COMMON       dr        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr        dark  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON       dr       glare     mean_gain       100     -8.2307   -8.8300    -7.7380
 ALWAYS3            COMMON       dr       glare     mean_ssim       100     -0.0050   -0.0059    -0.0043
 ALWAYS3            COMMON       dr       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr       glare  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON       dr       noise     mean_gain       100     -7.2577   -7.7439    -6.8728
 ALWAYS3            COMMON       dr       noise     mean_ssim       100     -0.0192   -0.0230    -0.0148
 ALWAYS3            COMMON       dr       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr       noise  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON       dr       shade     mean_gain       100      5.8039    5.1732     6.3852
 ALWAYS3            COMMON       dr       shade     mean_ssim       100      0.0207    0.0143     0.0253
 ALWAYS3            COMMON       dr       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON       dr       shade  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON glaucoma        blur     mean_gain       100     -1.3174   -1.4812    -1.1606
 ALWAYS3            COMMON glaucoma        blur     mean_ssim       100     -0.0293   -0.0313    -0.0273
 ALWAYS3            COMMON glaucoma        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma        blur  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON glaucoma    contrast     mean_gain       100      0.0300   -0.0578     0.1217
 ALWAYS3            COMMON glaucoma    contrast     mean_ssim       100     -0.0195   -0.0209    -0.0179
 ALWAYS3            COMMON glaucoma    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma    contrast  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON glaucoma        dark     mean_gain        98      3.4967    3.3329     3.6383
 ALWAYS3            COMMON glaucoma        dark     mean_ssim        98      0.0262    0.0231     0.0299
 ALWAYS3            COMMON glaucoma        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma        dark  mean_applied       100      0.9800    0.9500     1.0000
 ALWAYS3            COMMON glaucoma       glare     mean_gain       100     -3.1757   -3.3856    -2.9730
 ALWAYS3            COMMON glaucoma       glare     mean_ssim       100     -0.0018   -0.0022    -0.0015
 ALWAYS3            COMMON glaucoma       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma       glare  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON glaucoma       noise     mean_gain       100     -1.7271   -1.8561    -1.6151
 ALWAYS3            COMMON glaucoma       noise     mean_ssim       100     -0.0029   -0.0051    -0.0007
 ALWAYS3            COMMON glaucoma       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma       noise  mean_applied       100      1.0000    1.0000     1.0000
 ALWAYS3            COMMON glaucoma       shade     mean_gain       100      2.9757    2.7654     3.1950
 ALWAYS3            COMMON glaucoma       shade     mean_ssim       100      0.0123    0.0103     0.0146
 ALWAYS3            COMMON glaucoma       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3            COMMON glaucoma       shade  mean_applied       100      0.9800    0.9500     1.0000
  HYBRID          GEOMETRY      amd        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd        blur     mean_ssim       100     -0.0111   -0.0132    -0.0092
  HYBRID          GEOMETRY      amd        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd    contrast     mean_gain       100     -1.2535   -1.5481    -0.9828
  HYBRID          GEOMETRY      amd    contrast     mean_ssim       100      0.0045    0.0030     0.0059
  HYBRID          GEOMETRY      amd    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd    contrast  mean_applied       100      0.3000    0.2433     0.3584
  HYBRID          GEOMETRY      amd        dark     mean_gain        98      2.0953    1.5192     2.6182
  HYBRID          GEOMETRY      amd        dark     mean_ssim        98      0.0282    0.0198     0.0362
  HYBRID          GEOMETRY      amd        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd        dark  mean_applied       100      0.3233    0.2582     0.3867
  HYBRID          GEOMETRY      amd       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd       glare     mean_ssim       100     -0.0100   -0.0116    -0.0085
  HYBRID          GEOMETRY      amd       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd       noise     mean_gain       100     -2.3340   -2.6248    -2.0790
  HYBRID          GEOMETRY      amd       noise     mean_ssim       100     -0.0106   -0.0123    -0.0091
  HYBRID          GEOMETRY      amd       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd       noise  mean_applied       100      0.4900    0.4333     0.5400
  HYBRID          GEOMETRY      amd       shade     mean_gain       100      0.3932   -0.0838     0.8800
  HYBRID          GEOMETRY      amd       shade     mean_ssim       100      0.0157    0.0113     0.0208
  HYBRID          GEOMETRY      amd       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY      amd       shade  mean_applied       100      0.5333    0.4400     0.6184
  HYBRID          GEOMETRY       dr        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr        blur     mean_ssim       100     -0.0429   -0.0605    -0.0280
  HYBRID          GEOMETRY       dr        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr    contrast     mean_gain       100     -1.2243   -1.4898    -0.9828
  HYBRID          GEOMETRY       dr    contrast     mean_ssim       100     -0.0123   -0.0246    -0.0003
  HYBRID          GEOMETRY       dr    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr    contrast  mean_applied       100      0.2833    0.2249     0.3384
  HYBRID          GEOMETRY       dr        dark     mean_gain        98      3.8883    2.9242     4.8694
  HYBRID          GEOMETRY       dr        dark     mean_ssim        98      0.0245    0.0098     0.0382
  HYBRID          GEOMETRY       dr        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr        dark  mean_applied       100      0.2967    0.2382     0.3533
  HYBRID          GEOMETRY       dr       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr       glare     mean_ssim       100     -0.0335   -0.0465    -0.0201
  HYBRID          GEOMETRY       dr       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr       noise     mean_gain       100     -3.1942   -3.4871    -2.8619
  HYBRID          GEOMETRY       dr       noise     mean_ssim       100     -0.0372   -0.0445    -0.0290
  HYBRID          GEOMETRY       dr       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr       noise  mean_applied       100      0.1700    0.1233     0.2167
  HYBRID          GEOMETRY       dr       shade     mean_gain       100      0.6540    0.0712     1.2872
  HYBRID          GEOMETRY       dr       shade     mean_ssim       100      0.0016   -0.0081     0.0114
  HYBRID          GEOMETRY       dr       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY       dr       shade  mean_applied       100      0.2400    0.1583     0.3284
  HYBRID          GEOMETRY glaucoma        blur     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma        blur     mean_ssim       100     -0.0198   -0.0258    -0.0143
  HYBRID          GEOMETRY glaucoma        blur mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma        blur  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma    contrast     mean_gain       100     -1.0756   -1.3334    -0.8172
  HYBRID          GEOMETRY glaucoma    contrast     mean_ssim       100      0.0039   -0.0006     0.0088
  HYBRID          GEOMETRY glaucoma    contrast mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma    contrast  mean_applied       100      0.2833    0.2298     0.3367
  HYBRID          GEOMETRY glaucoma        dark     mean_gain        98      2.4699    1.9249     3.1139
  HYBRID          GEOMETRY glaucoma        dark     mean_ssim        98      0.0277    0.0183     0.0396
  HYBRID          GEOMETRY glaucoma        dark mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma        dark  mean_applied       100      0.2967    0.2349     0.3667
  HYBRID          GEOMETRY glaucoma       glare     mean_gain       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma       glare     mean_ssim       100     -0.0145   -0.0202    -0.0106
  HYBRID          GEOMETRY glaucoma       glare mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma       glare  mean_applied       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma       noise     mean_gain       100     -2.3275   -2.5919    -2.0926
  HYBRID          GEOMETRY glaucoma       noise     mean_ssim       100     -0.0139   -0.0161    -0.0117
  HYBRID          GEOMETRY glaucoma       noise mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma       noise  mean_applied       100      0.1700    0.1167     0.2233
  HYBRID          GEOMETRY glaucoma       shade     mean_gain       100      0.0999   -0.3825     0.5551
  HYBRID          GEOMETRY glaucoma       shade     mean_ssim       100      0.0114    0.0056     0.0166
  HYBRID          GEOMETRY glaucoma       shade mean_coverage       100      0.0000    0.0000     0.0000
  HYBRID          GEOMETRY glaucoma       shade  mean_applied       100      0.2400    0.1700     0.3233
 ALWAYS3 ALWAYS3_REDUNDANT      amd        blur     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        blur     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        blur  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd    contrast     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd    contrast     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd    contrast  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        dark     mean_gain        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        dark     mean_ssim        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd        dark  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       glare     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       glare     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       glare  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       noise     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       noise     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       noise  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       shade     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       shade     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT      amd       shade  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        blur     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        blur     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        blur  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr    contrast     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr    contrast     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr    contrast  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        dark     mean_gain        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        dark     mean_ssim        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr        dark  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       glare     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       glare     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       glare  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       noise     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       noise     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       noise  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       shade     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       shade     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT       dr       shade  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        blur     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        blur     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        blur mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        blur  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma    contrast     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma    contrast     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma    contrast mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma    contrast  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        dark     mean_gain        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        dark     mean_ssim        98      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        dark mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma        dark  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       glare     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       glare     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       glare mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       glare  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       noise     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       noise     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       noise mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       noise  mean_applied       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       shade     mean_gain       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       shade     mean_ssim       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       shade mean_coverage       100      0.0000    0.0000     0.0000
 ALWAYS3 ALWAYS3_REDUNDANT glaucoma       shade  mean_applied       100      0.0000    0.0000     0.0000

## Custo computacional

           policy  n_images  n_runs  p50_ms  p95_ms  peak_rss_mib  peak_rss_delta_mib  mean_specific_profiles  median_temp_c
          ALWAYS3         6      18  89.185 125.376       124.352              20.680                   3.000            NaN
ALWAYS3_REDUNDANT         6      18 195.506 292.607       122.730              24.113                   3.000            NaN
           COMMON         6      18  52.743  88.510       120.984              18.168                   0.000            NaN
         GEOMETRY         6      18  33.528  39.083       120.984              17.648                   0.000            NaN
           HYBRID         6      18  66.064 109.022       120.988              19.844                   0.833            NaN
     LEGACY_FIXED         6      18 119.938 134.429       122.098              23.117                   3.000            NaN

## Decisao pendente

**Nenhuma arquitetura foi declarada superior clinicamente.**
Para decidir: forneca rotulos por doenca comprovados, modele as politicas com treinamento comparavel,
avalie em validacao e teste externos, e meca a inferencia TFLite no Raspberry Pi 4.
Utilize scripts/avaliar_predicoes.py ao receber predicoes de modelos treinados.
Nao interprete a classe de pasta Gondar como rotulos binarios das tres doencas.
