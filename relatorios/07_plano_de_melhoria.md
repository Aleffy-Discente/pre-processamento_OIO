# Plano de melhorias, prioridades e critérios de decisão

Este documento é um **plano proposto**. Não confundir nenhuma etapa abaixo com recurso já instalado ou resultado já obtido.

> **Atualização de 15/12/2026:** as ferramentas para A1, A2, B1, B2, C e E foram implementadas. Veja `docs/SOLUCOES_PLANO_MELHORIA.md` para comandos e primeiros resultados. O treino das sementes 43 e 44 e a medição no Raspberry Pi 4 ainda precisam ser executados.

## Prioridade A. Confirmar o que já foi treinado

**A1. Conferir e completar as sementes 42, 43 e 44.** O ZIP e o GitHub consultados contêm apenas a semente 42. É possível que 43 e 44 existam apenas no computador. Conferir antes de repetir. Não alterar `gondar_multiclass_splits.csv`, arquitetura ou parâmetros no mesmo conjunto de comparação.

**Medidas:** F1 macro e sensibilidade por classe em cada semente; média, desvio e amplitude; diferenças pareadas nas mesmas imagens. **Pergunta:** a pequena vantagem de ALWAYS3 é estável?

**A2. Registrar a GPU e o treinamento.** Confirmar `torch.cuda.is_available()` e guardar nome da placa, versão de PyTorch e CUDA, duração, parâmetros, época selecionada, consumo aproximado de VRAM. Isso melhora rastreabilidade, mas **não melhora automaticamente a qualidade diagnóstica**.

## Prioridade B. Controlar o conjunto de dados

**B1. Auditar imagens relacionadas.** Procurar arquivos com conteúdo muito semelhante, variações de nomes, possíveis capturas da mesma retina, diferenças de resolução e fontes de aquisição. Não atribuir identificadores de paciente sem evidência.

**B2. Separar avaliação por origem.** Comparar dentro de resoluções e fontes comuns a mais de uma classe. No Gondar, 300 × 300 aparece exclusivamente em DMRI, o que impede separar classe e resolução nessa parcela. Declarar o limite, em vez de inventar um controle impossível.

**B3. Usar fonte externa.** Conseguir dados com diagnóstico de cada condição e divisões por paciente. Reproduzir o teste sem usar a base externa para ajustar limiares durante desenvolvimento.

**Pergunta:** a vantagem de ALWAYS3 permanece quando as pistas de origem não permitem adivinhar a classe?

## Prioridade C. Isolar os filtros

Treinar uma referência GEOMETRY e uma COMMON e comparar com correções específicas **uma de cada vez**. Exemplos: COMMON mais CLAHE de RD, COMMON mais CLAHE de glaucoma, COMMON mais ajuste RGB de DMRI. Observar qual perfil melhora e qual prejudica, por condição de imagem. Registrar também a frequência de ativação e as saídas idênticas.

Comparar políticas fixas e adaptativas **com os mesmos filtros**, mudando somente a regra de ativação. Investigar quando alertas de desfoque ou de revisão bloqueiam correção de escurecimento. Validar o controle de qualidade contra uma amostra avaliada independentemente.

**Pergunta:** a diferença surge do filtro em si ou da regra que decide quando aplicá-lo?

## Prioridade D. Comparação que responde ao objetivo final

Desenvolver, para cada doença, uma classificação binária ou apropriada ao problema, com rótulos de presença e ausência conhecidos. Usar os mesmos pacientes, arquitetura de rede, treino, teste, parâmetros e inicializações em cada política. Selecionar critérios de decisão apenas na validação. Relatar:

- **Sensibilidade:** proporção de doentes identificados. Prioritária na triagem.
- **Especificidade:** proporção de pessoas sem a doença corretamente descartadas.
- **F1 e F2:** resumos da relação entre acertos positivos e casos não identificados.
- **AUC:** capacidade de separar exemplos positivos e negativos ao variar o ponto de corte.
- **Diferenças pareadas e intervalos de confiança:** tamanho e incerteza do ganho.
- **Erros por imagem e por origem:** descobrir onde a política ganha ou perde.

A configuração atual usa **90% de sensibilidade** e **85% de F1** como metas de referência. Essas metas não foram verificadas clinicamente. Não escolher um vencedor apenas com base em acurácia de quatro pastas.

## Prioridade E. Medir no dispositivo

Executar no **Raspberry Pi 4 de 2 GB**, com o mesmo tamanho de entrada e a versão do modelo prevista para implantação. Medir uma captura completa: leitura, preparação, correção, três inferências, pós-processamento, tempo total e consumo de memória do processo e do sistema. Repetir com imagens representativas e diferentes condições de qualidade.

Testar inferência sequencial para diminuir memória e comparar a execução de vistas repetidas com uma versão otimizada que evita processamento idêntico desnecessário. Medir os benefícios, não presumir que ocorrem.

## Matriz de decisão sugerida

1. **Segurança metodológica primeiro:** dados com rótulos confiáveis, sem vazamento conhecido, avaliação externa.
2. **Desempenho por doença:** comparar sensibilidade, especificidade e intervalos de confiança; não compensar uma doença muito ruim com média excelente em outra.
3. **Viabilidade embarcada:** considerar tempo e memória do fluxo completo no Raspberry Pi.
4. **Complexidade:** entre métodos com desempenho diagnóstico comparável e viáveis, preferir o que exige menos operações, manutenção e recursos.

**Não há ranking clínico pronto.** O resultado poderá favorecer um método comum, o híbrido ou os três filtros fixos. A hipótese a testar não deve virar premissa.

## Trabalho que NÃO priorizaria agora

Adicionar vários filtros novos ou elevar automaticamente a entrada para 384 × 384 antes de controlar a base. Uma resolução maior pode conservar detalhes, mas também pode ampliar a capacidade de aprender diferenças de origem e aumentar o custo. Ela é uma variável para experimento posterior, não uma correção já justificada.
