# Registro de verificacao do pacote

- Cobertura dos testes: equivalencia de saídas compartilhadas/redundantes, identidade da etapa comum, acionamento fixo dos três perfis com FOV confiável, não mutação da entrada, falhas controladas dos CSVs de predição, seleção de limiar só na validação, bootstrap por origem/paciente, montagem de entrada TFLite float e quantizada.
- Execução completa do novo fluxo com uma base local de imagens artificiais criadas apenas para teste de software.
- Os testes e o experimento com imagens artificiais do teste não demonstram validade clínica, desempenho em retinografias reais nem performance no Raspberry Pi 4.
- Arquivos brutos Gondar, modelos treinados, rótulos clínicos, banco de pacientes e `.git` **não** são incluídos no ZIP.
- Não é possível escolher método diagnosticamente superior nesta entrega sem modelos treinados e anotações externas adequadas.
