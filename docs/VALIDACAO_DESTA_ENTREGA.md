# Verificacao tecnica deste pacote

- Testes de manifesto em memoria e arquivos temporarios, sem imagens de pacientes.
- Treino real de MobileNetV3-Small com PyTorch em CPU e imagens artificiais, usando pesos inicializados do zero para **teste de software**, uma epoca, duas politicas e uma tarefa binaria ficticia. Nesse teste a funcao de pre-processamento foi simulada para nao depender dos arquivos originais do repositorio; a integracao completa com o codigo do equipamento ainda precisa ser executada localmente.
- Producao das previsoes de validacao e teste em arquivos CSV.
- Integracao com o avaliador da atualizacao anterior, produzindo limiares, metricas e diferencas pareadas, usando um numero minimo de amostras ajustado apenas para o teste de software.
- Os resultados produzidos nesses testes artificiais **nao sao estimativas de desempenho clinico, nem comparacao estatistica de metodos oftalmologicos**.
- Nao houve acesso aos rótulos por paciente, imagens originais de treino, modelos ja treinados das tres doencas ou ao Raspberry Pi 4. Nao foi executado treinamento clinico nem benchmark de inferencia embarcada.

Este ZIP e **aditivo** sobre a atualizacao anterior `OIO_hibrido_vs_3_perfis_atualizacao_2026-12-09.zip`, que introduziu `src/architecture_compare.py` e `src/diagnostic_compare.py`.
