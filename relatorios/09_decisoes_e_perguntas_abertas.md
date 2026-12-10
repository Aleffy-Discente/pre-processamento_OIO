# Registro de decisões e perguntas abertas

Este é um registro **datado**. Diferencia opções já adotadas no código de sugestões ainda não implementadas. O intuito é permitir que futuros bolsistas entendam *por que* uma decisão foi tomada e o que poderia fazê-la mudar.

## D01. Compartilhar operações comuns

- **Estado:** mantido como escolha de engenharia.
- **Motivo:** executar uma preparação idêntica uma vez evita repetição sem acrescentar informação.
- **Evidência:** no benchmark de 18 medições por método, ALWAYS3 teve mediana de 89,18 ms e ALWAYS3_REDUNDANT de 195,51 ms.
- **Ressalva:** a economia foi medida em PC Windows, não em Raspberry Pi 4.

## D02. Não assumir que simplicidade significa qualidade de diagnóstico

- **Estado:** revisão de recomendação anterior.
- **Motivo:** SSIM, MAE e tempo de execução medem coisas diferentes de reconhecer lesões. O método comum pode ser mais barato e ainda perder casos; o específico pode realçar informação útil ou criar artefatos.
- **Consequência:** COMMON, HYBRID e ALWAYS3 permanecem candidatos. Não impor filtro único como resultado antes da avaliação diagnóstica.

## D03. Não preencher diagnósticos independentes com nomes de pasta

- **Estado:** regra mantida.
- **Motivo:** as quatro pastas do Gondar não informam ausência das outras doenças nem identificador de paciente.
- **Consequência:** manter `diagnostic_manifest.csv` sem rótulos clínicos inventados e usar estudo multiclasse **apenas como exploração**.

## D04. Interpretar ALWAYS3 como melhor candidato exploratório, não como vencedor final

- **Estado:** interpretação após semente 42.
- **Evidência:** F1 macro de 94,54% no teste, versus 93,66% COMMON e 93,18% HYBRID.
- **Limite:** F1 com diferença de 1,37 ponto percentual para HYBRID e intervalo de confiança de -0,12 a +2,82 pontos percentuais; somente uma semente; confundimento por resolução.
- **Condição para revisão:** repetir treinamentos, avaliar subconjuntos comparáveis e bases independentes.

## D05. Tratar o viés de resolução como bloqueador de conclusão clínica

- **Estado:** atenção prioritária.
- **Evidência:** resolução 256 × 256 ocorre apenas em glaucoma e 300 × 300 apenas em DMRI nos metadados; uma referência que consulta somente resolução original acerta 63,60% das 577 imagens de teste.
- **Consequência:** não anunciar percentuais altos como qualidade clínica.

## D06. Priorizar desenho experimental antes de novos filtros

- **Estado:** proposta, ainda sem implementação completa.
- **Motivo:** testar mais técnicas na mesma base confundida pode aumentar acertos sem aumentar capacidade clínica.
- **Ação proposta:** investigar agrupamento por paciente, origem e resolução, medir efeito isolado dos filtros e validar externamente.

## Perguntas para a próxima reunião com o orientador

1. A equipe consegue obter rótulos de presença e ausência para cada doença, com autorização adequada?
2. Existem IDs de paciente, olho, data de captura ou origem do dispositivo nos datasets disponíveis?
3. Podemos montar um conjunto externo que não compartilhe a origem das fotos com o treinamento?
4. A equipe concorda em preservar o teste atual como exploratório e usar outro conjunto para confirmar mudanças?
5. Qual será a regra de decisão no equipamento real quando a captura estiver desfocada ou saturada? Solicitar outra foto, suspender uma análise ou gerar um alerta?
6. Quando será possível medir o fluxo completo no Raspberry Pi 4 de 2 GB?

## Modelo para registrar decisões novas

```markdown
### D07. Nome da decisão
- Data:
- Proposta:
- Alternativas consideradas:
- Evidência ou fonte:
- Decisão:
- Limitações:
- Próximo ponto de verificação:
```
