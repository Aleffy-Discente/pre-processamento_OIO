# Protocolo do estudo exploratório Gondar

## Pergunta

Ao classificar quatro classes **de origem** do Gondar, a mesma arquitetura MobileNetV3-Small tem desempenho diferente quando recebe três versões de cada retinografia produzidas por COMMON, HYBRID e ALWAYS3?

## Protocolo

1. O dataset é o manifesto local válido `data/metadata/manifest.csv`. Os rótulos `normal`, `dr`, `glaucoma` e `amd` vêm apenas das pastas e não equivalem a diagnósticos independentes por paciente.
2. Remove-se toda cópia exata pela mesma SHA-256. Hashes conflitantes entre classes são excluídos e registrados.
3. As divisões são estratificadas por classe, aproximadamente 70% treino, 15% validação e 15% teste, e agrupadas por nome-base dentro da classe. **Grupo não equivale a paciente**. A descoberta de outras duplicatas visuais pode exigir reconstruir as divisões em um novo estudo.
4. Para cada captura e política, `evaluate_policy` é chamado uma única vez, **antes** da consulta ao rótulo da classe. As três vistas seguem ordem fixa `dr`, `glaucoma`, `amd` para qualquer imagem, inclusive a classe normal.
5. MobileNetV3-Small compartilha os parâmetros nas três vistas. Para cada vista produz quatro logits; a média dos logits gera uma previsão de quatro classes. Cada política treina seu modelo com o mesmo número de parâmetros, mesma semente inicial, partições e orçamento máximo de treinamento. No teste, não há seleção de limiar clínico, apenas `argmax`.
6. O menor erro de entropia cruzada na **validação** seleciona o checkpoint. O teste não participa dessa escolha. No relatório, comparação de políticas por F1 macro, acurácia balanceada, recall por classe e AUC um contra todos, quando calculável.
7. As diferenças HYBRID menos ALWAYS3, HYBRID menos COMMON e ALWAYS3 menos COMMON devem ser avaliadas em observações pareadas. O intervalo de confiança usa reamostragem por grupo de nome-base estratificada por classe. Isso limita a falsa independência dos arquivos com o mesmo nome, mas **não resolve a falta de IDs de pacientes**.
8. Um classificador baseado somente em resolução, treinado no conjunto de treino, mede um possível confundimento da base. Se a resolução identificar as classes com facilidade, acurácia elevada da rede pode não significar identificação das alterações patológicas.
9. A comparação inicial é exploratória. Repetições de treinamento e um conjunto externo com rótulos adequados são necessários antes da seleção final da arquitetura.

## Questões que este pacote não resolve

- Nenhum `patient_id` verdadeiro. Há risco residual de vazamento por duplicatas visuais.
- A etiqueta `normal` não é comprovadamente negativa para todas as doenças; as outras pastas não comprovam ausência de comorbidades.
- A tarefa multiclasse usa uma rede de quatro saídas, diferente do projeto de três modelos independentes. Portanto, seus resultados não são medidas de triagem clínica.
- Pesos PyTorch não são TensorFlow Lite e não podem ser usados diretamente no Raspberry Pi sem conversão e testes.
- Resultados de tempo do PC não substituem benchmarks em CPU e RAM do Raspberry Pi 4 de 2 GB.
- Esta pesquisa não substitui avaliação clínica nem autorização para uso em pacientes.

## Proteção contra seleção antecipada

Não altere as divisões para melhorar um resultado de teste. Evite ajustes iterativos a partir de `test`; use `validation` para escolher hiperparâmetros. Depois de muitas iterações sobre o mesmo teste, uma nova base externa será necessária para confirmar o resultado.
