# Auditoria de rotulos por pares do mesmo olho

Gerado por `src/auditoria_rotulos.py`. Vereditos no corte de inliers 30: IC95% da taxa de rotulos opostos contra a metade do acaso.

Nao achar contradicao NAO prova que o rotulo esta certo. Em RD e DMRI a doenca pode mudar entre exames do mesmo olho.

```
        base  corte  n_pares  discordantes  taxa  acaso  ic95_inf  ic95_sup               veredito
        ADAM     20       42             3 0.071  0.346     0.025     0.190                       
        ADAM     30       35             2 0.057  0.346     0.016     0.186           inconclusivo
        ADAM     40       30             2 0.067  0.346     0.018     0.213                       
       G1020     20       92            31 0.337  0.412     0.249     0.438                       
       G1020     30       67            22 0.328  0.412     0.228     0.447 ROTULO NAO CORRESPONDE
       G1020     40       46            18 0.391  0.412     0.264     0.535                       
       IDRiD     20       12             2 0.167  0.468     0.047     0.448                       
       IDRiD     30        9             2 0.222  0.468     0.063     0.547           inconclusivo
       IDRiD     40        9             2 0.222  0.468     0.063     0.547                       
   Messidor2     20       74            12 0.162  0.387     0.095     0.262                       
   Messidor2     30       33             6 0.182  0.387     0.086     0.344           inconclusivo
   Messidor2     40       24             5 0.208  0.387     0.092     0.405                       
       ORIGA     20        9             1 0.111  0.383     0.020     0.435                       
       ORIGA     30        8             1 0.125  0.383     0.022     0.471           inconclusivo
       ORIGA     40        8             1 0.125  0.383     0.022     0.471                       
      PAPILA     20        0             0   NaN  0.328     0.000     1.000                       
      PAPILA     30        0             0   NaN  0.328     0.000     1.000  sem pares suficientes
      PAPILA     40        0             0   NaN  0.328     0.000     1.000                       
      REFUGE     20       26             0 0.000  0.180     0.000     0.129                       
      REFUGE     30       22             0 0.000  0.180     0.000     0.149           inconclusivo
      REFUGE     40       19             0 0.000  0.180     0.000     0.168                       
REFUGE (val)     20       27             0 0.000  0.180     0.000     0.125                       
REFUGE (val)     30       26             0 0.000  0.180     0.000     0.129           inconclusivo
REFUGE (val)     40       18             0 0.000  0.180     0.000     0.176                       
```
