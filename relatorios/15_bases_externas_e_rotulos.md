# Como avançar para dados com rótulos de doença

## Por que o Gondar não encerra a avaliação

A organização do Gondar cria quatro categorias de origem, mas não informa, por imagem, a presença ou ausência independente das três doenças. Uma fotografia classificada como glaucoma não garante ausência de RD ou DMRI. Também faltam identificadores confiáveis de pacientes.

As três tarefas finais exigem rótulos específicos e verificáveis, negativos confirmados e divisão cuidadosa por paciente quando possível.

## Fontes a investigar

| Fonte | Uso candidato | Cuidado |
| --- | --- | --- |
| IDRiD | Retinopatia diabética: níveis e anotações de lesões | Verificar o protocolo e utilizar a divisão oficial. |
| REFUGE | Glaucoma, referência clínica de positivo e negativo | Verificar acesso e rótulos clínicos disponíveis por divisão. |
| PAPILA | Glaucoma com informação de ambos os olhos e identificação por paciente | Manter os dois olhos da mesma pessoa na mesma divisão. A classe suspeita requer definição prévia. |
| RFMiD | Retinopatia diabética e DMRI, rótulos múltiplos na mesma imagem | A coluna `ODC` indica escavação do disco óptico e **não pode ser renomeada como diagnóstico confirmado de glaucoma**. |
| ODIR-5K | Estudo de múltiplas categorias e consistência entre olhos, com metadados de paciente | O rótulo `D` refere-se a diabetes na classificação principal. Não usar `D=1` como confirmação automática de RD em cada olho. Confirmar o nível dos rótulos. |

### Páginas para consultar e termos de uso

- IDRiD: https://idrid.grand-challenge.org/Data/
- REFUGE: https://refuge.grand-challenge.org/Details/
- PAPILA, documentação do conjunto: https://www.nature.com/articles/s41597-022-01388-1
- RFMiD, artigo original e acesso: https://www.mdpi.com/2306-5729/6/2/14
- ODIR-5K, página do desafio: https://odir2019.grand-challenge.org/dataset/

Essas fontes foram pesquisadas em 9 de dezembro de 2026. Os dados **não acompanham** esta atualização. Verifique licenças, disponibilidade e exigências dos autores antes de baixar ou redistribuir.

## Modelo de entrada exigido

Veja `relatorios/modelo_manifesto_externo.csv`. Cada linha corresponde a uma imagem e deve registrar `dataset`, `image_id`, `path`, `patient_id`, `split`, `dr`, `glaucoma`, `amd` e `annotation_source`.

Cada rótulo usa `1` quando há presença confirmada, `0` quando há ausência confirmada e célula vazia quando não há avaliação. Um arquivo chamado `normal.jpg` não recebe três zeros por conveniência. O campo de paciente não pode ser inventado. O campo de origem da anotação deve identificar uma fonte real e verificável.

O comando `scripts/auditar_base_externa.bat --manifest data/metadata/base_externa.csv` verifica esses campos, contagens por doença, valores ausentes e pacientes repetidos entre divisões. Não cria classificações nem treina modelos. Com rótulos e dados corretos, uma etapa posterior adaptará os três treinamentos binários, com sensibilidade e especificidade por doença.

## Prioridade concreta

1. Conseguir ao menos uma base adequada por doença. Para glaucoma, PAPILA é especialmente interessante pelo identificador de paciente. Para RD, IDRiD permite avaliar preservação das lesões. Para DMRI, RFMiD fornece uma classe anotada, embora com menos exemplos positivos.
2. Conferir o que cada rótulo representa. Não transformar sinais auxiliares ou doenças relacionadas em diagnóstico confirmado.
3. Auditar a base, separar treino, validação e teste corretamente e manter exemplos negativos válidos.
4. Só então retomar a comparação das políticas COMMON, HYBRID e ALWAYS3 com modelos independentes.

A classificação original de quatro pastas continua útil para investigação de implementação, mas não é validação clínica.
