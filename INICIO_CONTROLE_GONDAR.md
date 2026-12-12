# Próxima etapa do OIO+: controle dos vieses do Gondar

Atualização aditiva para extrair na **raiz** de `pre-processamento_OIO`. Não altera os treinamentos existentes nem apaga dados ou resultados. A saída dos novos experimentos fica em pastas próprias.

## Por que não basta mudar todas as imagens para 224 × 224?

O estudo atual já redimensiona as imagens para 224 × 224 antes da MobileNet. Mesmo assim, os tamanhos originais estão associados às classes e podem indicar diferenças de câmera, enquadramento, foco ou processamento anterior. Uma imagem que começou com 256 pixels e foi ampliada para 224 não carrega o mesmo nível de detalhe de uma originalmente muito maior. Padronizar os pixels de entrada **não** elimina a associação entre fonte e rótulo.

Com os metadados publicados em 9 de dezembro de 2026, o grupo de resolução original 512 × 512 contém 2.478 imagens, mas somente três classes: normal, RD e glaucoma. Não há DMRI. O novo experimento de 512 × 512 serve para verificar se a comparação entre métodos muda quando esse fator é controlado em parte. Ele **não** resolve a comparação clínica das três doenças.

## Ordem recomendada no PowerShell

1. Confira a auditoria sem abrir as imagens. Não treina redes.

   ```powershell
   .\scripts\auditar_vieses_gondar.bat
   ```

   Resultado: `results/gondar/auditoria_v2/`. Examine `RELATORIO.md`, `resolucao_pureza.csv`, `reanalise_512_tres_classes.csv`, `previsao_so_resolucao_por_classe.csv` e `sementes_presentes.csv`.

2. Procure cópias visuais que podem ter nomes ou formatos diferentes.

   ```powershell
   .\scripts\auditar_vieses_gondar.bat --buscar-semelhantes
   ```

   Esse comando lê as imagens em `data/raw/gondar/`. A planilha `candidatos_duplicatas.csv` indica pares **suspeitos** e se estão em conjuntos diferentes. Confira as imagens manualmente. Não marque pacientes iguais sem uma identificação confiável. O programa não altera divisões nem rótulos.

   Para testar inicialmente 100 arquivos, sem fazer a auditoria visual completa:

   ```powershell
   .\scripts\auditar_vieses_gondar.bat --buscar-semelhantes --max-imagens 100
   ```

   Atenção: arquivos ausentes são reportados em `imagens_nao_lidas.csv`. Os limiares de semelhança são heurísticos. Um par não listado pode ser duplicata, e um par listado pode ser diferente. Se houver candidatos entre treino e teste, investigue isso antes de confiar nos resultados.

3. Verifique a amostra com tamanho original controlado. Não treina redes.

   ```powershell
   .\scripts\treinar_gondar_512.bat --auditar
   ```

   Contagens esperadas: 1.733 imagens no treino, 379 na validação e 366 no teste, total 2.478. Três categorias: normal, RD e glaucoma.

4. Faça um teste funcional do novo treinamento, separado dos resultados completos.

   ```powershell
   .\scripts\treinar_gondar_512.bat --piloto --pesos none --epochs 1 --policies GEOMETRY COMMON
   ```

   O piloto sem pesos pré-treinados **não** tem valor diagnóstico. A intenção é confirmar PyTorch, CUDA e a geração dos arquivos.

5. Execute o estudo exploratório com as quatro políticas, se a auditoria não revelar um problema grave que exija refazer as divisões.

   ```powershell
   .\scripts\treinar_gondar_512.bat --seeds 42 43 44
   ```

   Métodos: GEOMETRY, COMMON, HYBRID e ALWAYS3. Resultados: `results/gondar/resolucao_512_v1/`. Usa pesos ImageNet e a GPU quando o PyTorch detecta CUDA. Em caso de falha, o programa preserva modelos já concluídos e valida a assinatura da configuração ao retomá-los.

6. Complete também o estudo original de **quatro classes**, se faltarem as sementes 43 e 44:

   ```powershell
   .\scripts\treinar_gondar_multiclasse.bat --seeds 42 43 44
   ```

   Não use `--sobrescrever` sem necessidade. **Não compare os F1 de três e quatro classes como se fossem a mesma tarefa.** Compare as políticas *dentro* de cada estudo.

## Preparação para bases externas

Depois de obter dados com rótulos efetivos para cada doença, crie um CSV seguindo o cabeçalho em `relatorios/modelo_manifesto_externo.csv` e execute:

```powershell
.\scripts\auditar_base_externa.bat --manifest data/metadata/base_externa.csv
```

O programa aceita 1 para doença confirmada, 0 para ausência confirmada e célula vazia para diagnóstico desconhecido. Não converta rótulos de pasta do Gondar em resultados clínicos. Se o conjunto não fornecer identificador de paciente, deixe a coluna vazia e registre essa limitação.

O auditor não importa automaticamente ODIR, RFMiD, IDRiD, REFUGE ou PAPILA. Antes de treinar, é necessário verificar a definição de cada rótulo, o nível de anotação por imagem ou paciente, a licença e os conjuntos oficiais.

## O que enviar para revisão

Compacte `results/gondar/auditoria_v2/` após a auditoria, e, se treinar, `results/gondar/resolucao_512_v1/` excluindo pesos `model_state.pt`. Inclua os CSVs e `model_metadata.json` de cada política. Os arquivos da base e as imagens não precisam ser enviados neste primeiro momento.

## Cuidado científico

O teste original já foi analisado e motivou o experimento. Portanto, os resultados de 512 × 512 **são uma análise exploratória do mesmo conjunto**, não uma validação final independente. A confirmação exigirá dados novos ou um conjunto externo que não tenha sido utilizado para decidir mudanças.
