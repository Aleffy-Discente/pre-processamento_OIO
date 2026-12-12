# Auditoria de cópias, divisões dos dados e pacientes

## Problema

O código anterior eliminou arquivos exatamente iguais por SHA-256 e mantém nomes-base iguais dentro de uma mesma divisão. Isso é positivo, mas duas versões da mesma foto podem ter nomes, extensões ou níveis de compressão diferentes. Duas fotos do mesmo paciente podem ser distintas e não serem reconhecidas como cópias. O Gondar analisado não disponibiliza identificadores de pacientes.

Se uma foto ou captura quase idêntica aparecer no treinamento e no teste, os indicadores de desempenho poderão ser artificialmente elevados. Isso deve ser verificado antes de alterar a arquitetura.

## Nova auditoria

O comando `scripts/auditar_vieses_gondar.bat --buscar-semelhantes` calcula dois resumos perceptuais por imagem, chamados pHash e dHash, e procura pares de arquivos com resumos próximos.

O resultado `results/gondar/auditoria_v2/candidatos_duplicatas.csv` informa caminhos de ambos os arquivos, classes de origem, divisões, diferenças entre resumos e se o par cruza treinamento, validação e teste. A coluna `decisao` fica **vazia** para revisão manual.

Essas medidas não têm valor clínico. Imagens de retinas diferentes podem se parecer, e capturas do mesmo paciente com iluminação, ângulo ou olho diferentes podem passar despercebidas. O script não remove arquivos, não modifica rótulos e não afirma que dois pacientes são iguais.

## Procedimento de revisão

1. Priorizar pares com `cross_split=1` ou `cross_class=1`.
2. Abrir ambas as imagens e verificar se mostram exatamente a mesma captura ou uma versão dela. Registrar `mesma_captura`, `diferente` ou `incerto` na coluna `decisao`.
3. Não interpretar semelhança da aparência como mesmo paciente. Para isso é necessário identificador real ou fonte confiável.
4. Se houver cópias confirmadas entre divisões, criar **uma nova versão** de divisões agrupando capturas relacionadas. Não reescrever silenciosamente o arquivo antigo nem reaproveitar seus resultados como validação final.
5. Se houver imagens iguais rotuladas em classes diferentes, suspender a sua utilização até resolver a inconsistência da anotação.

Este pacote implementa a detecção de candidatos e a documentação. Ele **não** cria automaticamente novos conjuntos de treino e teste a partir de suspeitas. Essa decisão dependerá da revisão dos pares.

## Status ainda não resolvido

Até receber os arquivos da auditoria visual, **não sabemos** quantos pares semelhantes existem. Não afirmar que foi constatado vazamento de dados por paciente. A ausência de `patient_id` continua sendo uma limitação real, mesmo que nenhum par suspeito apareça.
