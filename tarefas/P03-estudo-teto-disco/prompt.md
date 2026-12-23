# Pedido original (23/12/2026)

> não estou satisfeito com os resultados e não sei como melhorar. Será que é as métricas do HYBRID? O detector do disco que n está bom? Como descobrir oq está dando errado para chegar na sensibilidade de 95%? Se desenvolvermos uma forma 100% precisa de detectar o disco optico vai ajudar? Caso a imagem não tenha o disco optico por algum motivo mesmo assim vai recortar? Ou vai mandar a retina inteira? Joguei algumas dúvidas mas pode desenvolver mais hipotes. Estou desesperado por ideias. Me faça perguntas para evitar refatoração, e para evitar que você faça algo que não esta no escopo

## Respostas às perguntas de escopo

| Pergunta | Resposta |
|---|---|
| O que conta como sucesso? | Base nova, sensibilidade de 95% com especificidade ≥ 50% |
| O que a tarefa entrega? | Medir o teto do disco: disco na posição correta × detector atual |
| Quais dados novos? | Marcar o disco à mão |
| O que pode mudar? | Só o pré-processamento; rede e resolução fixas |
