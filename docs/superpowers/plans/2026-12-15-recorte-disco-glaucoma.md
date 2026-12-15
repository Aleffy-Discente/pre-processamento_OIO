# Recorte do disco óptico para glaucoma — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Localizar o disco óptico, recortá-lo na resolução nativa, usar o recorte como vista de glaucoma nas arquiteturas (Etapa A) e num classificador binário com limiar por sensibilidade (Etapa B, REFUGE).

**Architecture:** Módulos novos em `src/`, sem tocar nos cinco arquivos da impressão digital v1. O treino reutiliza `gondar_multiclass_train.train_policy` trocando só a função de renderização, como `filter_isolation.train_isolation` já faz.

**Tech Stack:** Python 3.10+, OpenCV, NumPy, pandas, PyTorch/torchvision (MobileNetV3-Small), unittest.

**Spec:** `docs/superpowers/specs/2026-12-15-recorte-disco-glaucoma-design.md`

## Global Constraints

- Não alterar: `src/architecture_compare.py`, `src/adaptive.py`, `src/preprocessing.py`, `src/quality.py`, `src/gondar_multiclass_train.py`.
- Entrada da rede 224 × 224; recorte de classificação = 4 DD; CLAHE-LAB clip 1,5 (grid 8) no recorte.
- Confiança mínima do disco = 2,5. DD esperado = diâmetro do campo ÷ 7 para 45°.
- Limiar só na validação; alvo padrão de sensibilidade 0,95; tabela com alvos 0,90, 0,95, 0,98, 1,00.
- Saídas: `results/gondar/recorte_disco_v1/`, `results/refuge/detector_disco/`, `results/refuge/glaucoma_binario_v1/`.
- Testes: `python -m unittest discover -s tests`.

## Review Focus

1. Disco encostado na borda do campo: recorte sai 224×224×3 uint8 com borda refletida, sem erro de índice (teste em Task 1).
2. Imagem sem campo detectável (toda preta ou toda clara): `locate_disc` não quebra, devolve `confidence` baixa (Task 1).
3. Imagens grandes (2124×2056 no REFUGE): coordenadas do disco reprojetadas corretamente para o original (Task 1, teste com imagem 4× maior).
4. Validação sem nenhum positivo ou sem nenhum limiar que atinja o alvo: `choose_threshold_for_sensitivity` devolve o menor score positivo e marca `target_reached=False` (Task 4).
5. `labels.csv` do REFUGE aponta `images/g0001.jpg`, mas o arquivo está em `images/train/images/g0001.jpg`: o leitor resolve pelo `orig_split` (Task 2).

---

### Task 1: Localizador e recorte do disco

**Files:**
- Create: `src/optic_disc.py`
- Test: `tests/test_optic_disc.py`

**Interfaces:**
- Produces:
  - `expected_disc_diameter(fov_mask: np.ndarray, fov_degrees: float = 45.0) -> float`
  - `vessel_map(rgb: np.ndarray) -> np.ndarray` (float32, black-hat no verde, kernel ≈ 15 px a 768)
  - `glare_mask(rgb: np.ndarray, fov: np.ndarray, dilation: int) -> np.ndarray` (uint8; L ≥ p99,5 e saturação baixa)
  - `@dataclass Disc(cx: float, cy: float, radius: float, confidence: float, reliable: bool)` com `dd` = 2·radius; coordenadas **no sistema da imagem original**.
  - `locate_disc(rgb: np.ndarray, cfg: dict, work: int = 768, fov_degrees: float = 45.0, min_confidence: float = 2.5) -> Disc`
  - `square_crop(rgb: np.ndarray, cx: float, cy: float, side: float, out: int) -> np.ndarray` (borda `BORDER_REFLECT_101`, `INTER_AREA`)
  - `disc_crop(rgb: np.ndarray, disc: Disc, dd_factor: float = 4.0, out: int = 224, clahe_clip: float | None = 1.5) -> np.ndarray`

- [ ] **Step 1: Testes que falham**: `test_finds_synthetic_disc` (retina sintética 600×600, disco claro r=40 em (420,300) com vasos convergentes; reflexo mais claro em (150,150) — centro a < 0,5 DD do real), `test_coordinates_in_original_scale` (mesma retina 4× maior: centro escala 4×), `test_crop_at_border_shape` (disco a 10 px da borda: saída `(224,224,3) uint8`), `test_blank_image_low_confidence` (imagem preta: `reliable is False`, sem exceção).
- [ ] **Step 2:** `python -m unittest tests.test_optic_disc` → FAIL (módulo inexistente).
- [ ] **Step 3:** Implementar. `locate_disc` usa `quality.fov_mask` no quadrado de trabalho (`resize_long` + `letterbox` para `work`), a nota z(brilho L suavizado σ=DD/4) + 0,5·z(vasos suavizados σ=DD/2) dentro do campo erodido 0,3 DD, exclui reflexo (se < 50 % do campo), raio por Otsu no R em janela de 2 DD (aceito se 0,3–0,75 DD), e reprojeta para o original desfazendo o letterbox.
- [ ] **Step 4:** testes PASS.
- [ ] **Step 5:** Commit `optic_disc: localizador e recorte do disco`.

### Task 2: Avaliação do detector no REFUGE

**Files:**
- Create: `src/refuge.py`, `src/disc_detector_eval.py`, `scripts/avaliar_detector_disco.py`, `scripts/avaliar_detector_disco.bat`
- Test: `tests/test_refuge_detector.py`

**Interfaces:**
- Consumes: `locate_disc`, `disc_crop` (Task 1).
- Produces:
  - `read_refuge(root: Path) -> pd.DataFrame` com colunas `image_id, path (absoluto), mask_path, split ('train'|'validation'|'test'), glaucoma (0/1), camera`. Resolve `images/<orig_split>/images/<orig_name>`; máscara `.bmp` ou `.png` de mesmo nome em `mask/`; `val`→`validation`.
  - `disc_from_mask(mask: np.ndarray) -> tuple[float, float, float]` (cx, cy, dd vertical do disco = pixels < 255).
  - `evaluate_detector(frame: pd.DataFrame, cfg: dict) -> pd.DataFrame` (por imagem: `dist_dd`, `hit` = dist < 0,5 DD, `radius_error_rel`, `confidence`, `reliable`, `ms`).
  - Script grava `results/refuge/detector_disco/{por_imagem.csv, resumo.csv, piores_casos.jpg, RELATORIO.md}`; opção `--max-imagens`.

- [ ] **Step 1:** Testes: `test_disc_from_mask` (máscara sintética 255 com disco 128 r=50 e escavação 0 r=20 em (200,150): retorna (200,150,~100)); `test_read_refuge_paths` (árvore temporária com `labels.csv` de 2 linhas, `g0001.jpg` em train e `V0001.jpg` em val: paths existem, splits `train`/`validation`); `test_evaluate_detector_synthetic` (retina sintética da Task 1 com máscara correspondente: `hit == True`).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementar; resumo por split e câmera: `hit_rate`, mediana de `dist_dd`, taxa `reliable`, `hit_rate` entre os `reliable`.
- [ ] **Step 4:** PASS.
- [ ] **Step 5:** Commit.

### Task 3: Políticas `_DISCO` (Etapa A)

**Files:**
- Create: `src/disc_policies.py`, `scripts/recorte_disco.py`, `scripts/recorte_disco.bat`
- Modify: `src/filter_isolation.py` (generalizar `train_isolation`)
- Test: `tests/test_disc_policies.py`

**Interfaces:**
- Consumes: `locate_disc`, `disc_crop`; `architecture_compare.evaluate_policy`.
- Produces:
  - `DISC_POLICIES = {'COMMON_DISCO': ('COMMON', False, False), 'ALWAYS3_DISCO': ('ALWAYS3', True, False), 'HYBRID_DISCO': ('HYBRID', True, True)}` → (base, clahe, só_se_confiável).
  - `evaluate_disc_policy(rgb, cfg, policy) -> (state, outputs, common_ms, total_ms)` no formato de `evaluate_policy`; outputs de `dr` e `amd` idênticos à base; `glaucoma` = `disc_crop` da imagem **original** com o disco localizado, `clahe_clip=1.5` ou `None`; `specific_actions` inclui `'disc_crop'` ou `'disc_fallback'`. O recorte sai da imagem **original** (resolução nativa), sem as correções fotométricas da etapa comum (que são calculadas sobre o campo inteiro e não valem para o recorte); a única diferença entre as políticas `_DISCO` é o CLAHE e a regra de confiança. (Decisão do plano; ajusta o texto do design "recorte da imagem COMMON".)
  - `filter_isolation.train_isolation(..., evaluator=evaluate_isolation, output_name='isolamento_filtros_v1', fingerprint=module_fingerprint)` — parâmetros novos com padrão que preserva o comportamento atual.
  - `inspect(root, cfg, split='validation', per_class=12) -> dict` grava `results/gondar/recorte_disco_v1/inspecao/{folha_recortes.jpg (local, não versionar), confianca_por_classe.csv, confianca_por_resolucao.csv, RELATORIO.md}`.
  - Script: `--inspecionar`, `--treinar --seeds ... --policies ...` (padrão `COMMON COMMON_DISCO ALWAYS3 ALWAYS3_DISCO HYBRID HYBRID_DISCO`), `--exigir-gpu`; ao final consolida com `gondar_seeds.consolidate(root, settings, output, policies)`.

- [ ] **Step 1:** Testes: `test_only_glaucoma_view_changes` (para as 3 políticas, vistas `dr`/`amd` iguais à base), `test_hybrid_fallback_when_unreliable` (patch `locate_disc` → `reliable=False`: vista glaucoma do HYBRID_DISCO == do HYBRID, ação `disc_fallback`), `test_common_disco_no_clahe` (patch `disc_crop` e conferir `clahe_clip=None`), `test_train_isolation_default_unchanged` (assinatura antiga ainda funciona — chamar com mocks como em `tests/test_novas_prioridades.py`).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** PASS + suíte completa.
- [ ] **Step 5:** Commit.

### Task 4: Binário glaucoma × normal com limiar por sensibilidade (Etapa B)

**Files:**
- Create: `src/glaucoma_binary.py`, `scripts/treinar_glaucoma_binario.py`, `scripts/treinar_glaucoma_binario.bat`, `config/glaucoma_binary.json`
- Test: `tests/test_glaucoma_binary.py`

**Interfaces:**
- Consumes: `read_refuge` (Task 2), `evaluate_disc_policy` (Task 3), `evaluate_policy`.
- Produces:
  - `config/glaucoma_binary.json`: `{"dataset":"refuge","refuge_root":"C:/Users/aleff/Downloads/COMPET/dataset/refuge","policies":["COMMON","COMMON_DISCO","ALWAYS3_DISCO"],"seeds":[42,43,44],"input_size":224,"batch_size":16,"epochs":15,"patience":4,"learning_rate":0.0001,"weight_decay":0.0001,"pretrained":"imagenet","sensitivity_targets":[0.90,0.95,0.98,1.0],"primary_target":0.95,"bootstrap_repeats":1000,"bootstrap_seed":20261215,"output_root":"results/refuge/glaucoma_binario_v1"}` (`--refuge` sobrescreve o caminho).
  - `choose_threshold_for_sensitivity(y: np.ndarray, score: np.ndarray, target: float) -> dict` → `threshold` (maior limiar com sensibilidade ≥ alvo na validação), `val_sensitivity`, `val_specificity`, `target_reached: bool`.
  - `operating_points(val: pd.DataFrame, test: pd.DataFrame, targets, repeats, seed) -> pd.DataFrame` → por alvo: `threshold, val_sens, test_sens, test_spec, fn, fp, n_pos, n_neg`, IC95% de sens/espec por bootstrap estratificado.
  - `render_view(rgb, cfg, policy) -> np.ndarray` 224×224×3: `COMMON` → vista glaucoma do COMMON (imagem inteira); `_DISCO` → vista glaucoma da política `_DISCO`.
  - `train_binary(root, cfg_bin, policy, seed, frame) -> pd.DataFrame` (previsões de validação e teste: `image_id, split, truth, score, seed, policy`); MobileNetV3-Small 1 logit, `BCEWithLogitsLoss(pos_weight=n_neg/n_pos)`, seleção por menor perda de validação, cache em disco por política em `data/processed/glaucoma_binary/`, `TrainingEnvironmentLog`.
  - Relatório `RELATORIO.md`: tabela de pontos de operação por política (média das sementes e por semente), AUC, e diferença pareada de falsos negativos no alvo 0,95.

- [ ] **Step 1:** Testes: `test_threshold_reaches_target` (y=[1,1,1,1,0,0,0,0], score=[.9,.8,.6,.3,.7,.2,.1,.05], alvo .75 → threshold .6, sens .75, `target_reached`), `test_threshold_target_one` (alvo 1,0 → threshold .3), `test_threshold_no_positive` (sem positivos → `target_reached False`, sem exceção), `test_operating_points_columns` (colunas e `fn+tp==n_pos`), `test_render_view_shapes` (cada política → `(224,224,3) uint8`), `test_train_binary_smoke` (patch do backbone por rede minúscula, 1 época, 8 imagens sintéticas → previsões de validação e teste).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** PASS + suíte completa.
- [ ] **Step 5:** Commit.

### Task 5: Guarda da impressão digital, execução nos dados reais e documentação

**Files:**
- Test: `tests/test_fingerprint_guard.py`
- Modify: `docs/SOLUCOES_PLANO_MELHORIA.md` (seção "Recorte do disco"), `relatorios/09_decisoes_e_perguntas_abertas.md` (D11)

- [ ] **Step 1:** `test_v1_fingerprint_files_unchanged`: SHA-256 (com fim de linha normalizado para LF) dos cinco arquivos igual aos valores de `origin/main@71bed4e`, gravados no teste.
- [ ] **Step 2:** PASS.
- [ ] **Step 3:** Rodar na máquina do usuário (leve): `avaliar_detector_disco` no REFUGE inteiro e `recorte_disco --inspecionar`. Registrar os números na doc.
- [ ] **Step 4:** Commit, push, PR. Treinos (Etapas A e B) ficam para o usuário na GPU: `scripts\recorte_disco.bat --treinar --exigir-gpu` e `scripts\treinar_glaucoma_binario.bat --exigir-gpu`.
