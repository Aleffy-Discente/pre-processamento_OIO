# Auditoria do LAG (P05)

Gerado por `src/glaucoma_lag.py`.

**Nenhum criterio de parada atingido** (rotulo que nao corresponde, ou AUC de cor ou area do campo acima de 0.7).

- Fotos: 4854, 1711 com glaucoma; com problema de leitura: 0.
- Muito escuras (p50 < 30): 4, 3 com glaucoma.
- Dentro do LAG: 0 copias exatas e 87 pares quase identicos (hash visual), 6 com rotulos opostos.
- Contra ADAM, G1020, IDRiD, Messidor2, ORIGA, PAPILA, REFUGE: 0 copias exatas e 0 pares quase identicos.

O hash visual nao reconhece a mesma foto com outro recorte; as fotos do LAG ja vem recortadas.

## Pares do mesmo olho com rotulos opostos

```
base  corte  n_pares  discordantes  taxa  acaso  ic95_inf  ic95_sup             veredito
 LAG     20      200             0 0.000  0.456     0.000     0.019                     
 LAG     30      160             0 0.000  0.456     0.000     0.023 sem indicio de troca
 LAG     40      119             0 0.000  0.456     0.000     0.031                     
```

Veredito no corte de 30 pontos. Nao achar contradicao NAO prova que o rotulo esta certo.

## Medidas simples contra o rotulo

```
             medida criterio   auc doentes_tem_valor
   cor_fracao_verde      sim 0.685             menor
          cor_verde      sim 0.641             menor
         area_campo      sim 0.621             maior
cor_fracao_vermelho      sim 0.619             maior
           cor_azul      sim 0.610             menor
    cor_fracao_azul      sim 0.561             menor
       cor_vermelho      sim 0.550             menor
              bytes          0.825             menor
           contrast          0.718             menor
            nitidez          0.677             menor
                p50          0.590             menor
```

AUC de cada medida sozinha, sem direcao. So as marcadas em `criterio` valem para a parada.
