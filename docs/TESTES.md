# Testes e verificações

## Como rodar

- Todos os testes: `oio.bat testes` (Windows) ou `./oio.sh testes` (Linux, Raspberry Pi). Equivale a `python -m unittest discover -s tests`.
- Um arquivo de teste: `python -m unittest tests.test_optic_disc`.
- `tests/test_fingerprint_guard.py` falha se algum dos 5 arquivos da impressão digital v1 mudar.
- Experimento pareado antigo, amostra de 8 imagens: `oio.bat pareado`; completo: `oio.bat pareado_completo`.

Os testes usam imagens artificiais e não medem desempenho clínico.

## Verificação da primeira entrega


- Quatro testes automatizados executados com sucesso (`python -m unittest discover -s tests -v`).
- Validação do formato dos sete notebooks com `nbformat`.
- Execução sequencial de todas as células de código dos notebooks 02 a 08 com oito imagens reais retiradas do ZIP fornecido, duas por classe. Foram mantidos os parâmetros de processamento de 512 px; o benchmark usou quatro imagens, uma repetição e um aquecimento para limitar o custo do teste.
- Nenhuma das 3.848 imagens foi reprocessada em lote nesta entrega. Os CSV existentes foram inspecionados, e somente as oito imagens necessárias foram extraídas.
- As saídas do teste não são resultados experimentais definitivos. A configuração entregue mantém a amostra de 200 imagens, a exploração/verificação e o benchmark de até 40 imagens com três repetições.
- A execução ocorreu no ambiente de desenvolvimento desta entrega, não no Raspberry Pi 5. O ambiente emitiu um aviso de inicialização de uma biblioteca externa de planilhas sem relação com os notebooks; os testes e a execução terminaram com código zero.
- Não foi realizada avaliação clínica, validação anatômica, classificação de doenças ou medição de viabilidade embarcada.

Os notebooks foram entregues sem saídas para não incluir imagens médicas.

## Verificação do pacote de estudo diagnóstico


- Testes de manifesto em memoria e arquivos temporarios, sem imagens de pacientes.
- Treino real de MobileNetV3-Small com PyTorch em CPU e imagens artificiais, usando pesos inicializados do zero para **teste de software**, uma epoca, duas politicas e uma tarefa binaria ficticia. Nesse teste a funcao de pre-processamento foi simulada para nao depender dos arquivos originais do repositorio; a integracao completa com o codigo do equipamento ainda precisa ser executada localmente.
- Producao das previsoes de validacao e teste em arquivos CSV.
- Integracao com o avaliador da atualizacao anterior, produzindo limiares, metricas e diferencas pareadas, usando um numero minimo de amostras ajustado apenas para o teste de software.
- Os resultados produzidos nesses testes artificiais **nao sao estimativas de desempenho clinico, nem comparacao estatistica de metodos oftalmologicos**.
- Nao houve acesso aos rótulos por paciente, imagens originais de treino, modelos ja treinados das tres doencas ou ao Raspberry Pi 4. Nao foi executado treinamento clinico nem benchmark de inferencia embarcada.

Este ZIP e **aditivo** sobre a atualizacao anterior `OIO_hibrido_vs_3_perfis_atualizacao_2026-12-09.zip`, que introduziu `src/architecture_compare.py` e `src/diagnostic_compare.py`.

## Verificação do pacote de arquiteturas


- Cobertura dos testes: equivalencia de saídas compartilhadas/redundantes, identidade da etapa comum, acionamento fixo dos três perfis com FOV confiável, não mutação da entrada, falhas controladas dos CSVs de predição, seleção de limiar só na validação, bootstrap por origem/paciente, montagem de entrada TFLite float e quantizada.
- Execução completa do novo fluxo com uma base local de imagens artificiais criadas apenas para teste de software.
- Os testes e o experimento com imagens artificiais do teste não demonstram validade clínica, desempenho em retinografias reais nem performance no Raspberry Pi 4.
- Arquivos brutos Gondar, modelos treinados, rótulos clínicos, banco de pacientes e `.git` **não** são incluídos no ZIP.
- Não é possível escolher método diagnosticamente superior nesta entrega sem modelos treinados e anotações externas adequadas.
