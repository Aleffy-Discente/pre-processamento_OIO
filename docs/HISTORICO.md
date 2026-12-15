# Histórico das entregas

Resumo dos pacotes ZIP aplicados sobre o repositório antes do uso do Git como fonte única. Substitui os antigos `INICIO_*.md` e `PATCH_INFO*.json` da raiz (o texto completo continua no histórico do Git).

- **OIO comparacao de arquiteturas - hibrido versus tres perfis** (2026-12-09-arch-v2). Base: `b19d556be75701ebc66b4afc930b474924f95322`. Arquivo de origem: `PATCH_INFO.json`.
- **OIO+ etapa de controle de resolucao e vieses** (2026-12-09). Base: `2f93523d29ffc62f6d5010509dc51b5c5289c3c3`. Arquivo de origem: `PATCH_INFO_CONTROLE.json`.
- **Exploracao Gondar quatro classes: COMMON vs HYBRID vs ALWAYS3** (2026-12-09). Base: `Aleffy-Discente/pre-processamento_OIO, main b19d556 + duas atualizacoes anteriores`. Arquivo de origem: `PATCH_INFO_GONDAR.json`.

## Guias de início antigos

- `INICIO_CONTROLE_GONDAR.md`: Próxima etapa do OIO+: controle dos vieses do Gondar. Atualização aditiva para extrair na **raiz** de `pre-processamento_OIO`. Não altera os treinamentos existentes nem apaga dados ou resultados. A saída dos novos experimentos fica em pastas próprias.
- `INICIO_DIAGNOSTICO.md`: OIO+: estudo do efeito do pre-processamento no desempenho dos modelos. Este patch e **aditivo**. Extraia o ZIP diretamente na raiz do repositorio `pre-processamento_OIO`, **por cima da atualizacao anterior de arquiteturas**. Nao apague `data/`, `.git/`, `results/`, `notebooks/` ou os arquiv
- `INICIO_EXPERIMENTO.md`: Nova comparacao de arquiteturas do OIO+. Este pacote atualiza o experimento anterior. Extraia **o conteudo** do ZIP na raiz do repositorio `pre-processamento_OIO`, mantendo `data/`, `.git/`, `config/experiment.json` e os notebooks antigos.
- `INICIO_GONDAR_MULTICLASSE.md`: OIO+: comparação exploratória de quatro classes com o Gondar. Esta atualização **adiciona** um estudo separado da avaliação diagnóstica. Nenhum `confirmed_dr`, `confirmed_glaucoma`, `confirmed_amd` ou `patient_id` será preenchido artificialmente. **Não substitui** o futuro estudo c

## Interpretação dos resultados anteriores


Os relatórios antigos de `paired/exploration` fizeram uma triagem técnica com recuperação por pixels, latência e cobertura do campo retiniano. Eles não provam que E01 é superior para classificar RD, glaucoma ou DMRI. Métodos dominados nessa triagem não devem ser descartados da avaliação diagnóstica.

O novo experimento `architectures` compara COMMON, HYBRID e ALWAYS3 usando exatamente a mesma etapa comum. O resultado do pacote anterior continua disponível como referência de pesquisa, mas não determina a política vencedora.

No cálculo das métricas, sintéticos diferentes originados da mesma captura permanecem ligados pelo mesmo `image_id`. Não são pacientes independentes. Os CSVs de recuperação não incluem rótulos de qualidade ou de doença confirmados por profissionais.
