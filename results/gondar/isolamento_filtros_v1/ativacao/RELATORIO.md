# Isolamento de filtros: frequencia de ativacao (sem treino)

Particao: validation. Imagens: 48.

ISO_X aplica so o filtro do perfil X, sempre; ISO_X_ADAPT usa a regra do HYBRID.
As outras duas vistas sao identicas ao COMMON.

## Resumo

            policy  profile  adaptive  n_images  activation_rate  identical_rate  mean_abs_diff  median_ms
           ISO_AMD      amd     False        48            1.000           0.000          5.647    108.548
     ISO_AMD_ADAPT      amd      True        48            0.583           0.417          3.281    111.035
            ISO_DR       dr     False        48            1.000           0.000          9.788    103.546
      ISO_DR_ADAPT       dr      True        48            0.062           0.938          0.661     99.006
      ISO_GLAUCOMA glaucoma     False        48            1.000           0.000          3.798    103.074
ISO_GLAUCOMA_ADAPT glaucoma      True        48            0.062           0.938          0.260     94.468

## Por que a regra adaptativa nao aplicou o filtro

            policy                          reason  n
     ISO_AMD_ADAPT                            blur 16
     ISO_AMD_ADAPT                    blur;clipped  3
     ISO_AMD_ADAPT                         clipped  1
      ISO_DR_ADAPT                            blur 16
      ISO_DR_ADAPT                    blur;clipped  3
      ISO_DR_ADAPT                         clipped  1
      ISO_DR_ADAPT criterio_do_perfil_nao_atendido 25
ISO_GLAUCOMA_ADAPT                            blur 16
ISO_GLAUCOMA_ADAPT                    blur;clipped  3
ISO_GLAUCOMA_ADAPT                         clipped  1
ISO_GLAUCOMA_ADAPT criterio_do_perfil_nao_atendido 25

## Ativacao por classe de origem (diagnostico de vies, NAO usada no processamento)

            policy source_class  activation_rate
           ISO_AMD          amd            1.000
           ISO_AMD           dr            1.000
           ISO_AMD     glaucoma            1.000
           ISO_AMD       normal            1.000
     ISO_AMD_ADAPT          amd            0.000
     ISO_AMD_ADAPT           dr            0.750
     ISO_AMD_ADAPT     glaucoma            0.583
     ISO_AMD_ADAPT       normal            1.000
            ISO_DR          amd            1.000
            ISO_DR           dr            1.000
            ISO_DR     glaucoma            1.000
            ISO_DR       normal            1.000
      ISO_DR_ADAPT          amd            0.000
      ISO_DR_ADAPT           dr            0.000
      ISO_DR_ADAPT     glaucoma            0.083
      ISO_DR_ADAPT       normal            0.167
      ISO_GLAUCOMA          amd            1.000
      ISO_GLAUCOMA           dr            1.000
      ISO_GLAUCOMA     glaucoma            1.000
      ISO_GLAUCOMA       normal            1.000
ISO_GLAUCOMA_ADAPT          amd            0.000
ISO_GLAUCOMA_ADAPT           dr            0.000
ISO_GLAUCOMA_ADAPT     glaucoma            0.083
ISO_GLAUCOMA_ADAPT       normal            0.167

Se a taxa de ativacao difere muito entre classes, o proprio filtro vira uma pista de origem.
Proximo passo: `scripts/treinar_isolamento_filtros.py` treina estas politicas com a mesma rede.