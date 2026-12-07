# Verificação desta entrega

- Quatro testes automatizados executados com sucesso (`python -m unittest discover -s tests -v`).
- Validação do formato dos sete notebooks com `nbformat`.
- Execução sequencial de todas as células de código dos notebooks 02 a 08 com oito imagens reais retiradas do ZIP fornecido, duas por classe. Foram mantidos os parâmetros de processamento de 512 px; o benchmark usou quatro imagens, uma repetição e um aquecimento para limitar o custo do teste.
- Nenhuma das 3.848 imagens foi reprocessada em lote nesta entrega. Os CSV existentes foram inspecionados, e somente as oito imagens necessárias foram extraídas.
- As saídas do teste não são resultados experimentais definitivos. A configuração entregue mantém a amostra de 200 imagens, a exploração/verificação e o benchmark de até 40 imagens com três repetições.
- A execução ocorreu no ambiente de desenvolvimento desta entrega, não no Raspberry Pi 5. O ambiente emitiu um aviso de inicialização de uma biblioteca externa de planilhas sem relação com os notebooks; os testes e a execução terminaram com código zero.
- Não foi realizada avaliação clínica, validação anatômica, classificação de doenças ou medição de viabilidade embarcada.

Os notebooks foram entregues sem saídas para não incluir imagens médicas.
