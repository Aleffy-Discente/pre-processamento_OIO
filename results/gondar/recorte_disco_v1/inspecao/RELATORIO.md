# Inspecao do recorte do disco no Gondar (sem treino)

Particao: validation. Imagens: 577.

## Confianca por classe de pasta

source_class   n  reliable_rate  confidence_median  dd_px_median  ms_median
         amd  79           0.86               3.60         42.35     102.60
          dr 180           0.72               2.94         73.14     106.53
    glaucoma 151           0.78               3.14         36.57     103.80
      normal 167           0.71               2.88         73.14     105.80

Se `reliable_rate` difere muito entre classes, a regra do HYBRID_DISCO vira pista da classe.

## Por resolucao

resolution source_class   n  reliable_rate  dd_px_median
 1848x1224     glaucoma   1           1.00        264.00
 2124x2056           dr   2           1.00        303.43
 2300x1900          amd   1           1.00        325.58
 2464x1632     glaucoma   3           0.67        352.00
   256x256     glaucoma  86           0.79         36.57
 2592x1728           dr   1           1.00        347.14
 2592x1728     glaucoma  11           1.00        370.29
   300x300          amd  78           0.86         42.24
 3046x2572           dr   4           1.00        435.14
 3046x2572       normal   3           1.00        435.14
 3152x3000           dr   4           1.00        421.56
 3152x3000       normal   4           1.00        421.56
   512x512           dr 169           0.70         73.14
   512x512     glaucoma  50           0.72         73.14
   512x512       normal 160           0.69         73.14

`dd_px_median` pequeno (por exemplo < 40 px) indica recorte ampliado de imagem pequena.
`folha_recortes.jpg` (local, nao versionar): confira se o disco esta no centro.