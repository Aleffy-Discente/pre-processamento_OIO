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

## Como rodar

Todos os comandos passam por um único ponto de entrada na raiz: `oio.bat <comando>` no Windows ou `./oio.sh <comando>` no Linux e no Raspberry Pi. `oio.bat ajuda` lista os comandos. Opções extras vão direto para o script.

| Comando | O que faz |
|---|---|
| `testes` | roda todos os testes |
| `sementes` / `consolidar` | treina (ou reaproveita) as sementes 42, 43 e 44 do estudo de 4 pastas / só consolida |
| `gondar`, `piloto`, `auditar_gondar`, `gondar_512` | estudo de 4 pastas do Gondar, piloto, auditoria do split, controle 512 × 512 |
| `vazamento`, `vieses`, `base_externa` | auditorias de quase-duplicatas, vieses e bases externas |
| `auditar_rótulos` | fotos do mesmo olho com rótulos opostos, por base (`config/levantamento_bases.json`) |
| `isolar_filtros` | efeito de cada filtro isolado (`--ativacao` ou `--treinar`) |
| `detector_disco`, `recorte_disco`, `glaucoma_binario` | detector do disco no REFUGE, Etapa A e Etapa B do recorte |
| `glaucoma_generalizacao` | glaucoma dentro × fora da base, recorte do disco e aumento de dados (`--conferir`, `--piloto`, `--retomar`, `--revisao`) |
| `disco_teto` | teto do disco óptico: recorte do detector atual × disco marcado à mão (`--marcar`, `--conferir`, `--detector`, `--piloto`, `--retomar`) |
| `efficientnet` | EfficientNet-B0 × MobileNetV3-Small nas três doenças, testando em base nunca vista (`--piloto`, `--retomar`) |
| `retinopatia_aptos` | retinopatia com o APTOS no treino, treino com os graus 0 a 4 e 512 px (`--auditar`, `--conferir-p04`, `--piloto`, `--retomar`) |
| `glaucoma_lag` | glaucoma com o LAG no treino e no teste, recorte de 2,5 diâmetros do disco e duas entradas (`--auditar`, `--marcar`, `--escala`, `--conferir-p04`, `--piloto`, `--retomar`) |
| `efeito_filtros` | os filtros ajudam? `GEOMETRY` × `HYBRID` × `ALWAYS3` nas três doenças, em foto original e piorada (`--conferir-p04`, `--piloto`, `--retomar`) |
| `arquiteturas`, `arquiteturas_completo`, `congelar`, `verificar` | comparação de arquiteturas (fluxo dos notebooks) |
| `raspberry` | benchmark no Raspberry Pi 4 |

Exemplo: `oio.bat recorte_disco --treinar --exigir-gpu`. Qualquer `scripts/<nome>.py` também pode ser chamado pelo nome (`oio.bat exportar_modelo_onnx --seed 42`).

Os notebooks 02 a 08 usam `data/metadata/manifest.csv` e `samples.csv`; execute-os nessa ordem, ajuste só com as imagens de exploração e congele a configuração antes da verificação.

## Trocar o dataset

Edite `config/experiment.json`:

- `dataset.name`: identificador único da nova base, usado no diretório de resultados.
- `dataset.root`: caminho relativo à raiz, por exemplo `data/raw/nova_base`.
- `dataset.manifest` e `dataset.samples`: caminhos exclusivos para a nova base, por exemplo `data/metadata/nova_base/manifest.csv` e `data/metadata/nova_base/samples.csv`.
- `dataset.classes`: mapeamento entre nomes de pastas e rótulos de origem. Para dados sem rótulo organizados em uma pasta, use `{".": "unlabeled"}`.
- `samples_per_class` e `seed`: definem a amostra se o CSV ainda não existe.

Se os CSV não existirem, as funções de `src/data.py` criam os metadados e a amostra automaticamente na primeira execução. Isso lê as imagens da nova base uma vez. Para modificar a amostra, use novos caminhos ou remova somente o CSV de amostras correspondente, nunca o dataset. O formato atual suporta imagens organizadas em pastas ou uma pasta sem rótulo; bases com planilhas, múltiplos rótulos ou divisões oficiais exigem um adaptador de metadados. Não use o rótulo da doença para selecionar correções.

## Estrutura

- `AGENTS.md`: regras do projeto para pessoas e agentes de IA; cada pasta principal tem o seu, com as regras locais. `CLAUDE.md` é o resumo para o Claude Code.
- `tarefas/`: uma pasta por tarefa, com o plano aprovado antes da implementação e o registro da execução (`tarefas/AGENTS.md`).
- `oio.bat`, `oio.sh`: ponto de entrada único (veja acima).
- `src/`: código reutilizável. Não edite `architecture_compare.py`, `adaptive.py`, `preprocessing.py`, `quality.py` e `gondar_multiclass_train.py`: eles formam a impressão digital do estudo v1 (`tests/test_fingerprint_guard.py`).
- `scripts/`: um `.py` por tarefa; `scripts/oio.py` é o despachante.
- `config/`: parâmetros de cada estudo (`gondar_multiclass.json`, `recorte_disco.json`, `glaucoma_binary.json`...).
- `notebooks/`: exploração e figuras.
- `relatorios/`: relatórios numerados para a equipe; comece por `relatorios/README.md`.
- `docs/`: métodos e guias (`TESTES.md`, `SOLUCOES_PLANO_MELHORIA.md`, `HISTORICO.md`, `desenho/`).
- `results/<base>/<estudo>/`: saídas de cada estudo, com `RELATORIO.md`.
- `data/raw/` (fora do Git), `data/metadata/` (splits e manifestos), `data/processed/` (cache, fora do Git).

O `work_size` padrão é 512 px; padding preserva a proporção. A ampliação de imagens menores não recupera detalhes. Os limites de qualidade são pontos de partida, não critérios médicos. Não use as saídas para decisões clínicas.

## Verificação de funcionamento

```bash
oio.bat testes          # ou ./oio.sh testes
```

O benchmark inclui uma referência mínima, um pipeline compartilhado e um pipeline redundante. Não contém treinamento ou inferência. Reproduza no Raspberry Pi 4 Model B (2 GB), o equipamento-alvo, antes de concluir a viabilidade embarcada. Para o fluxo completo com inferência, use `scripts/benchmark_raspberry.py`.

Não publique retinografias, caminhos identificáveis ou resultados com imagens clínicas sem verificar licença e autorização. Os notebooks podem conter imagens quando executados; limpe as saídas antes de enviar ao GitHub.
