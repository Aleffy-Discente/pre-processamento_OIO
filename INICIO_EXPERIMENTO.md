# Nova comparacao de arquiteturas do OIO+

Este pacote atualiza o experimento anterior. Extraia **o conteudo** do ZIP na raiz do repositorio `pre-processamento_OIO`, mantendo `data/`, `.git/`, `config/experiment.json` e os notebooks antigos.

**Windows, primeira execucao:** abra `scripts/comparar_arquiteturas.bat` ou execute no PowerShell:

```powershell
.\scripts\comparar_arquiteturas.bat
```

Se o ambiente nao tiver as bibliotecas: ative `.venv` e instale `python -m pip install -r requirements.txt`. O script prefere `.venv\Scripts\python.exe` para evitar o Python global sem OpenCV.

**Depois de conferir a primeira execucao**, rode na ordem:

```powershell
.\scripts\comparar_arquiteturas_completo.bat
.\scripts\congelar_arquiteturas.bat
.\scripts\verificar_arquiteturas.bat
```

No Raspberry Pi 4, use os scripts `.sh` equivalentes. Os resultados vao para `results/gondar/architectures/exploration/` e `results/gondar/architectures/check/`.

## O que sera comparado

- `COMMON`: uma etapa comum adaptativa, sem filtros especificos.
- `HYBRID`: a mesma etapa comum e filtros especificos apenas quando acionados.
- `ALWAYS3`: a mesma etapa comum e tres filtros especificos fixos.
- `ALWAYS3_REDUNDANT`: tres recalculos completos da etapa comum para produzir as mesmas saidas de ALWAYS3.
- `GEOMETRY`: controle de geometria sem realce.
- `LEGACY_FIXED`: E03 antigo, com etapa comum fixa, para comparacao historica.

O experimento separa resultados por degradacao e calcula diferencas pareadas e intervalos de confianca com reamostragem de imagens originais. **Nao escolhe um vencedor clinico por SSIM, PSNR ou MAE.**

## Para responder a pergunta diagnostica

Ainda sao necessarios modelos e rotulos confirmados por doenca, com pacientes independentes entre treinamento, validacao e teste. Os scripts adicionais sao:

```powershell
python scripts\gerar_predicoes_tflite.py --modelos config\meus_modelos.json --rotulos data\metadata\rotulos_confirmados.csv
```

ou, se ja existir um CSV de predicoes:

```powershell
python scripts\avaliar_predicoes.py --csv caminho\predicoes.csv
```

Leia `docs/ARQUITETURAS_METRICAS.md` antes de preencher rotulos ou treinar os modelos. O ZIP nao contem modelos treinados nem imagens medicas. O script nao inventa rotulos com base em pastas do Gondar.
