# AGENTS.md: data

Herda o `AGENTS.md` da raiz. Só `data/metadata/` vai para o Git; `raw/`, `processed/` e `samples/` ficam fora.

- `raw/` e as bases externas (`dataset_root` dos configs) nunca são alterados, movidos ou apagados. Toda transformação é um script reprodutível que grava em outro lugar.
- `processed/` é cache: pode ser apagado e refeito pelos scripts.
- `metadata/`: manifestos e divisões. Divisão nova vira arquivo novo (ou `_vN`), com `.provenance.json` quando houver; não reescreva a divisão de um estudo já publicado.
- `diagnostic_manifest.csv` não recebe rótulo clínico inferido de nome de pasta.
- Rótulo suspeito (ex.: validação do REFUGE, relatório 18): registre no relatório e trate no script. Não corrija o arquivo da base.
- Nunca versione imagens, caminhos com nome de paciente ou planilhas clínicas.
