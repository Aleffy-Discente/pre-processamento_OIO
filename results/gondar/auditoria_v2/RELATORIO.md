# Auditoria de vieses do Gondar

Relatorio exploratorio gerado a partir de arquivos locais.

- Total de imagens unicas: 3844.
- Resolucao original 512 por 512: 2478 imagens.
- Essa resolucao possui as classes normal, RD e glaucoma; nao possui DMRI.
- O modelo de quatro classes atual ja padroniza a imagem em 224 por 224, mas isso nao elimina as pistas da origem.
- Veja `reanalise_512_tres_classes.csv` para desempenho dos modelos existentes, sem novo treinamento.
- Veja `sementes_presentes.csv` para identificar os treinos que faltam.
- Nao ajuste filtros para maximizar o teste anterior: novos ajustes exigem uma avaliacao independente.
- A busca de semelhantes e apenas triagem. Nao substitui IDs de paciente ou revisao humana.
- Controle de resolucao nao significa controle de camera, hospital ou processamento anterior.

## Busca visual de possiveis copias
- Imagens examinadas: 3844.
- Pares candidatos: 298.
- Pares salvos com divisao diferente: 136.
- Confira visualmente o CSV e nunca apague ou agrupe automaticamente.
