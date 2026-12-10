# Relatório automático de avaliação preliminar

Este relatório não identifica um método clinicamente superior.
Há duas métricas distintas: estabilidade frente à saída limpa da mesma política,
e recuperação em relação à retinografia original antes da degradação sintética.
As duas versões são reprojetadas para as coordenadas da captura original.
Isso mede estabilidade frente às degradações, não fidelidade ao original bruto.
Cobertura abaixo de 80% descarta a comparação de recuperação; avalie também
`geometry_changed_fraction` e `median_coverage` em comparison.csv.

## Resumo por método e perfil

method  profile  median_of_mae  median_of_ssim  combinations
   E00      amd        14.2210          0.8901            18
   E00       dr        14.2210          0.8901            18
   E00 glaucoma        14.2210          0.8901            18
   E01      amd        14.0675          0.8907            18
   E01       dr        14.0675          0.8907            18
   E01 glaucoma        14.0675          0.8907            18
   E02      amd        13.8954          0.8864            18
   E02       dr        13.8954          0.8864            18
   E02 glaucoma        13.8954          0.8864            18
   E03      amd        14.2631          0.8890            18
   E03       dr        14.0019          0.8608            18
   E03 glaucoma        14.4477          0.8766            18
   E04      amd        15.2393          0.8807            18
   E04       dr        15.0901          0.8831            18
   E04 glaucoma        15.1690          0.8819            18
   E05      amd        14.8971          0.8832            18
   E05       dr        14.8971          0.8832            18
   E05 glaucoma        14.8971          0.8832            18

## Triagem técnica preliminar

Frente de Pareto com maior ganho de recuperação, menor p50 e maior cobertura. Não é validação clínica.
Ganho positivo significa MAE menor em relação à captura sintética degradada.
Métodos dominados devem permanecer no CSV para análise posterior.

method  profile    n  valid_fraction  median_mae  median_ssim  median_restoration_gain  median_coverage  geometry_changed_fraction                         status   p50_ms
   E00      amd 1800          0.9922     11.9057       0.8953                   0.0000           1.0000                     0.0000      prioridade_tecnica_pareto  90.7695
   E00       dr 1800          0.9922     11.9057       0.8953                   0.0000           1.0000                     0.0000      prioridade_tecnica_pareto  90.7695
   E00 glaucoma 1800          0.9922     11.9057       0.8953                   0.0000           1.0000                     0.0000      prioridade_tecnica_pareto  90.7695
   E01      amd 1800          0.9922     11.8091       0.8971                   0.0000           0.9998                     0.0794      prioridade_tecnica_pareto  89.3813
   E01       dr 1800          0.9922     11.8091       0.8971                   0.0000           0.9998                     0.0794      prioridade_tecnica_pareto  89.3813
   E01 glaucoma 1800          0.9922     11.8091       0.8971                   0.0000           0.9998                     0.0794      prioridade_tecnica_pareto  89.3813
   E02      amd 1800          0.9922     10.7185       0.8939                  -3.3408           0.9998                     0.0794 dominado_nas_metricas_tecnicas 250.5819
   E02       dr 1800          0.9922     10.7185       0.8939                  -3.3408           0.9998                     0.0794 dominado_nas_metricas_tecnicas 250.5819
   E02 glaucoma 1800          0.9922     10.7185       0.8939                  -3.3408           0.9998                     0.0794 dominado_nas_metricas_tecnicas 250.5819
   E03      amd 1800          0.9922     10.9885       0.8952                  -3.9841           0.9998                     0.0794 dominado_nas_metricas_tecnicas 319.8600
   E03       dr 1800          0.9922     13.8815       0.8734                  -7.3100           0.9998                     0.0794 dominado_nas_metricas_tecnicas 319.8600
   E03 glaucoma 1800          0.9922     11.3247       0.8814                  -4.7263           0.9998                     0.0794 dominado_nas_metricas_tecnicas 319.8600
   E04      amd 1800          0.9922     14.5562       0.8884                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 101.8528
   E04       dr 1800          0.9922     14.9949       0.8769                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 101.8528
   E04 glaucoma 1800          0.9922     13.9713       0.8852                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 101.8528
   E05      amd 1800          0.9922     13.9141       0.8911                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 100.9594
   E05       dr 1800          0.9922     13.9141       0.8911                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 100.9594
   E05 glaucoma 1800          0.9922     13.9141       0.8911                   0.0000           0.9998                     0.0794 dominado_nas_metricas_tecnicas 100.9594

## Indicadores de qualidade

degradation            flag  detection_rate   n
       blur            blur        0.990000 300
       dark            dark        0.700000 300
   contrast    low_contrast        0.833333 300
      shade          uneven        0.846667 300
      glare glare_candidate        1.000000 300
   original            blur        0.400000 100
   original            dark        0.000000 100
   original    low_contrast        0.110000 100
   original          uneven        0.890000 100
   original glare_candidate        0.010000 100
   original color_candidate        0.980000 100

## Custo computacional

       method  n    p50_ms     p95_ms  peak_rss_mib  max_delta_rss_mib  median_cpu_temp_c  median_cpu_freq_mhz
  B00_minimal 16   7.99885   9.769300     99.421875           1.929688                NaN               2100.0
          E01 16  89.38125 115.380400    108.136719          12.875000                NaN               2100.0
          E00 16  90.76950 120.398350    108.132812          13.550781                NaN               2100.0
          E05 16 100.95935 125.952025    108.136719          12.683594                NaN               2100.0
          E04 16 101.85280 146.708850    108.136719          10.425781                NaN               2100.0
          E02 16 250.58190 357.038075    108.136719          18.933594                NaN               2100.0
E04_redundant 16 256.45260 299.375950    108.136719          10.425781                NaN               2100.0
          E03 16 319.86000 373.806800    114.929688          16.867188                NaN               2100.0

Linhas com cobertura insuficiente: 252 de 34200.

## Como filtrar candidatos

1. Elimine falhas geométricas, inconsistências e correções que amplificam artefatos.
2. Priorize E05 e E04; mantenha E00 como referência mínima e E03 como controle fixo.
3. Compare p50, p95 e RSS no Raspberry Pi 4 de 2 GB.
4. Não descarte E04 pelo SSIM. Faça comparação diagnóstica com modelos treinados
   sob protocolos equivalentes, em conjunto externo independente.
5. A ausência de IDs de paciente no Gondar impede atestar independência clínica.
