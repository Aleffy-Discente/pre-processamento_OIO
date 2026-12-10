# OIO+: comparação exploratória de quatro classes com o Gondar

Esta atualização **adiciona** um estudo separado da avaliação diagnóstica. Nenhum `confirmed_dr`, `confirmed_glaucoma`, `confirmed_amd` ou `patient_id` será preenchido artificialmente. **Não substitui** o futuro estudo com diagnósticos independentes.

## Instalação

1. Faça um commit ou cópia de segurança dos arquivos atuais.
2. Extraia este ZIP **na raiz** de `pre-processamento_OIO`, sobre as duas atualizações anteriores, a de arquiteturas e a de diagnóstico. Não extraia dentro de `scripts` ou `src`.
3. Preserve `data/raw/gondar/`, `data/metadata/manifest.csv`, `.git/`, `notebooks/` e `results/`.
4. O ZIP é aditivo. Não contém retinografias, pesos de IA nem exclusões de arquivos.

No PowerShell, dentro da pasta raiz:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -r requirements-diagnostico.txt
```

Para PyTorch e torchvision, consulte [a instalação oficial](https://pytorch.org/get-started/locally/) caso o comando acima apresente incompatibilidade. Use Python 3.11 ou 3.12 e execute o treinamento no **PC**, não no Raspberry Pi 4 de 2 GB. Na primeira execução com `imagenet`, o PyTorch poderá baixar os pesos públicos da rede.

## 1. Auditar e fixar as divisões

```powershell
.\scripts\auditar_gondar_multiclasse.bat
```

A auditoria lê `data/metadata/manifest.csv`, descarta duplicatas exatas e gera `data/metadata/gondar_multiclass_splits.csv` e seu `.provenance.json`. Ela agrupa arquivos com **mesmo nome-base dentro da mesma classe** antes de dividir em treino, validação e teste.

**Não é agrupamento por paciente:** não temos `patient_id`. Duplicatas visuais de nomes diferentes ainda podem vazar. A verificação por resolução é necessária, pois ela está associada à classe nesta base. O programa preserva as divisões criadas e não as reescreve sem intervenção explícita.

## 2. Treinar um piloto

```powershell
.\scripts\piloto_gondar_multiclasse.bat
```

O piloto usa cerca de 40 imagens por classe no treino, 12 na validação e 12 no teste, **por classe**, com duas épocas. Ele é um **teste funcional**, não uma conclusão científica. Os resultados ficam em `results/gondar/multiclass_v1/pilot/`.

Para teste técnico sem baixar pesos ImageNet:

```powershell
.\scripts\piloto_gondar_multiclasse.bat --pesos none
```

Essa alternativa treina do zero em apenas duas épocas e não deve ser usada para comparar precisão de métodos.

## 3. Treinar o estudo completo

```powershell
.\scripts\treinar_gondar_multiclasse.bat
```

Para verificar estabilidade entre três inicializações, use:

```powershell
.\scripts\treinar_gondar_multiclasse.bat --seeds 42 43 44
```

Cada política tem seu próprio treinamento, mas as partições, as classes, a rede MobileNetV3-Small e os parâmetros são iguais. O experimento requer recursos de PC e pode ser demorado. Os arquivos de cache ficam em `data/processed/gondar_multiclass/`. Não são dados originais e podem ocupar bastante espaço.

**Não execute `treinar_diagnostico.bat` com os rótulos de pasta.** Esse script continua reservado a diagnósticos independentes confirmados.

## 4. Resultados

`results/gondar/multiclass_v1/` terá:

- `RELATORIO.md`: resumo e ressalvas.
- `metrics_overall.csv`: acurácia, F1 macro, acurácia balanceada e AUC multiclasse por política.
- `metrics_per_class.csv`: precisão, recall, F1 e AUC um contra todos para normal, RD, glaucoma e DMRI.
- `paired_delta_bootstrap.csv`: diferenças pareadas e IC95 por grupo de nome-base, inclusive por classe.
- `confusion_matrices.csv` e `confusao_*.png`: erros entre as quatro categorias.
- `all_predictions.csv`: probabilidades das quatro classes, por imagem, política e semente.
- `resolution_baseline.csv`: precisão obtida usando **somente a resolução** como variável.
- `dataset_counts.csv`: contagens por classe e partição.
- `seed_42/<POLICY>/training_history.csv`, `model_state.pt`, `model_metadata.json`, `predictions.csv`.

Se o treino for interrompido, ele pode reutilizar políticas já concluídas desde que a configuração e a seleção de dados permaneçam iguais. Se modificar parâmetros, use outra pasta ou `--sobrescrever` para refazer explicitamente os resultados.

## Interpretação

A rede é um classificador **exploratório de quatro categorias**, com *três vistas por imagem* e **os mesmos pesos da rede compartilhados entre elas**. O modelo faz a média dos quatro logits de cada vista antes de escolher a classe. A política COMMON repete a mesma vista três vezes para que a estrutura de comparação seja igual; o equipamento final pode evitar inferências idênticas repetidas.

Isso **não equivale** a três modelos binários independentes de RD, glaucoma e DMRI. As categorias das pastas não comprovam ausência das outras doenças. O estudo também pode aprender a distinguir resoluções ou origens de imagens. Um resultado alto exige análise crítica de `resolution_baseline.csv`, duplicatas visuais e teste externo.

**Objetivo:** descobrir se, com um modelo real treinado nas mesmas imagens, HYBRID e ALWAYS3 alteram o reconhecimento das quatro classes de origem. A decisão clínica definitiva continua condicionada a rótulos confiáveis e avaliação no Raspberry Pi 4.
