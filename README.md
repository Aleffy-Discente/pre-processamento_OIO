# pre-processamento_OIO

Prova de conceito de pré-processamento adaptativo de retinografias para o Retina em Foco (OIO+). A imagem permanece inteira, exceto pela remoção opcional e conservadora das bordas do campo retiniano. O sistema prepara três versões independentes para RD, glaucoma e DMRI. Nenhuma função de processamento recebe o rótulo da imagem.

## Instalação

Python 3.10 ou superior. Na raiz do repositório:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / Raspberry Pi: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyter lab
```

No VS Code, selecione o kernel correspondente ao ambiente virtual.

## Uso com os arquivos atuais

Este pacote é uma atualização: extraia seu conteúdo **na raiz do repositório existente**. Mantenha `data/raw/gondar/`, `data/metadata/manifest.csv`, `data/metadata/samples.csv` e o notebook 01 que você já executou. Não é necessário refazer o notebook 01. Não inclui dados médicos nem arquivos `.git`.

O notebook 02 usa os CSV existentes e divide as 200 imagens em exploração e verificação. Execute 02, 03, 04, 05, 06, 07 e 08 nessa ordem. Ajuste somente com as imagens de exploração; congele a configuração antes da verificação. Os notebooks são entregues sem saídas gravadas.

## Trocar o dataset

Edite `config/experiment.json`:

- `dataset.name`: identificador único da nova base, usado no diretório de resultados.
- `dataset.root`: caminho relativo à raiz, por exemplo `data/raw/nova_base`.
- `dataset.manifest` e `dataset.samples`: caminhos exclusivos para a nova base, por exemplo `data/metadata/nova_base/manifest.csv` e `data/metadata/nova_base/samples.csv`.
- `dataset.classes`: mapeamento entre nomes de pastas e rótulos de origem. Para dados sem rótulo organizados em uma pasta, use `{".": "unlabeled"}`.
- `samples_per_class` e `seed`: definem a amostra se o CSV ainda não existe.

Se os CSV não existirem, as funções de `src/data.py` criam os metadados e a amostra automaticamente na primeira execução. Isso lê as imagens da nova base uma vez. Para modificar a amostra, use novos caminhos ou remova somente o CSV de amostras correspondente, nunca o dataset. O formato atual suporta imagens organizadas em pastas ou uma pasta sem rótulo; bases com planilhas, múltiplos rótulos ou divisões oficiais exigem um adaptador de metadados. Não use o rótulo da doença para selecionar correções.

## Arquivos

- `notebooks/02` a `08`: experimentos, gráficos, tabelas e benchmark.
- `src/`: código reutilizável, importado pelos notebooks.
- `config/experiment.json`: resoluções, limites heurísticos e parâmetros.
- `docs/experimental_protocol.md`: decisões, critérios e limitações.
- `results/<dataset>/figures/` e `metrics/`: resultados locais.
- `data/processed/<dataset>/<método>/<perfil>/`: PNG opcionais, desativados por padrão.

O `work_size` padrão é 512 px; padding preserva a proporção. A ampliação de imagens menores não recupera detalhes. Os limites de qualidade são pontos de partida, não critérios médicos. Não use as saídas para decisões clínicas.

## Verificação de funcionamento

```bash
python -m unittest discover -s tests -v
```

O benchmark inclui uma referência mínima, um pipeline compartilhado e um pipeline redundante. Não contém treinamento ou inferência. Reproduza no Raspberry Pi 4 Model B (2 GB), o equipamento-alvo, antes de concluir a viabilidade embarcada. Para o fluxo completo com inferência, use `scripts/benchmark_raspberry.py`.

Não publique retinografias, caminhos identificáveis ou resultados com imagens clínicas sem verificar licença e autorização. Os notebooks podem conter imagens quando executados; limpe as saídas antes de enviar ao GitHub.
