# Soluções implementadas para o plano de melhoria (15/12/2026)

Este documento liga cada problema dos relatórios (`relatorios/06`, `07` e `09`) ao código que o resolve ou o mede, ao comando para rodar e ao que já foi medido. Nada aqui transforma o estudo de quatro pastas em diagnóstico clínico.

## Regra usada em todas as mudanças

Os arquivos `src/architecture_compare.py`, `src/adaptive.py`, `src/preprocessing.py`, `src/quality.py` e `src/gondar_multiclass_train.py` entram na impressão digital do estudo de quatro pastas. **Nenhum deles foi alterado.** Assim, as sementes 43 e 44 podem ser treinadas com exatamente o mesmo código da semente 42, e o programa continua reaproveitando a 42.

## A1. Sementes 42, 43 e 44

- **Problema:** `config/gondar_multiclass.json` tem `training_seeds: [42]`. Além disso, rodar só `--seeds 43 44` reescrevia `metrics_overall.csv` sem a semente 42.
- **Solução:** `src/gondar_seeds.py` descobre todas as sementes no disco e calcula média, desvio, mínimo e máximo por política, e se a diferença pareada tem o mesmo sinal em todas as sementes. A consolidação roda automaticamente no fim de cada treino.
- **Comandos (Windows):**
  - `oio.bat sementes`: reaproveita a 42 e treina 43 e 44.
  - `oio.bat consolidar`: só consolida o que já existe.
- **Saída:** `results/gondar/multiclass_v1/RELATORIO_SEMENTES.md`, `estabilidade_entre_sementes.csv`, `consistencia_pareada_entre_sementes.csv`.

## A2. GPU e ambiente de treino

- **Achado:** os três modelos da semente 42 foram treinados na **CPU** (`training_device: cpu` em `model_metadata.json`), com cerca de 20 a 25 minutos por política.
- **Solução:** `src/training_environment.py` grava `ambiente_treino_*.json` com GPU, versões de PyTorch/CUDA, duração e pico de VRAM. A opção `--exigir-gpu` interrompe o treino se o CUDA não for detectado.
- **Atenção:** trocar CPU por GPU muda levemente os números (operações não determinísticas). Para a comparação entre sementes, prefira treinar 43 e 44 no mesmo dispositivo da 42 ou registre a diferença.

## Critério de checkpoint (limitação 5)

- O critério pré-definido continua sendo a **menor perda de validação**. `criterio_checkpoint.csv` mostra também a época de maior F1 de validação, só para transparência.
- Semente 42: menor perda nas épocas 5 (COMMON e ALWAYS3) e 3 (HYBRID); maior F1 na época 6 para as três. Não trocar o critério depois de ver o teste.

## B1. Quase-duplicatas e vazamento

- **Medido nesta máquina:** 3.844 imagens com hash perceptual; 298 pares candidatos, 136 entre partições diferentes. Com critério forte (pHash ≤ 2 e dHash ≤ 4, que na revisão visual de uma amostra eram de fato a mesma foto reexportada): **71 pares, 64 grupos**.
- **Vazamento:** **17 das 577 imagens de teste** (todas glaucoma) e 5 de validação têm cópia forte no treino. Há 1 grupo com classes de pasta diferentes.
- **Impacto na semente 42:** pequeno. Sem essas 17 imagens, o F1 macro cai de 94,54% para 94,35% (ALWAYS3), de 93,66% para 93,41% (COMMON) e de 93,18% para 92,91% (HYBRID). A ordem não muda.
- **Solução:** `src/leakage_audit.py` e `oio.bat vazamento`. Gera `teste_limpo_ids.csv` (reavaliação sem as cópias) e `grupos_quase_duplicatas.csv` (para manter cada grupo inteiro numa única partição em um futuro split v2). A partição atual não foi alterada.

## B2. Avaliação por resolução

- `consolidar_sementes` agora inclui a reanálise no recorte 512 × 512 (normal, RD e glaucoma), por semente. Na semente 42, o recall de glaucoma nesse recorte é 50% (ALWAYS3), 38% (COMMON) e 40% (HYBRID) no teste.

## C. Isolamento dos filtros

- **Solução:** `src/filter_isolation.py` cria `ISO_DR`, `ISO_GLAUCOMA`, `ISO_AMD` (só um filtro, sempre aplicado, sobre o COMMON) e as versões `_ADAPT` (mesmo filtro com a regra do HYBRID).
- **Comandos:** `oio.bat isolar_filtros --ativacao` (sem treino) e `oio.bat isolar_filtros --treinar` (mesma rede, partição e hiperparâmetros).
- **Medido em 48 imagens de validação (12 por classe):**
  - A regra adaptativa aplica o CLAHE de RD e de glaucoma em só **6%** das imagens. Na prática, as vistas de RD e glaucoma do HYBRID são quase iguais às do COMMON, o que ajuda a explicar por que os dois ficam próximos.
  - O alerta de desfoque (`blur`) bloqueia os filtros em 33% das imagens e marca **100% das imagens de DMRI e 0% das normais**. As fotos de DMRI têm 300 × 300 e são ampliadas para 512, o que reduz a variância do Laplaciano. O próprio controle de qualidade vira uma pista da classe de origem.
- **Proposta (não aplicada, muda o estudo):** calcular o desfoque na resolução original ou ignorá-lo quando `upsampled=True`. Isso exige retreinar todas as políticas como um estudo v2.

## E. Raspberry Pi 4

- **Solução:** `src/device_benchmark.py` e `scripts/benchmark_raspberry.py` medem a captura completa (leitura, pré-processamento, tensores, três inferências ou um modelo de três vistas, pós-processamento), RSS de pico, memória livre, temperatura e `vcgencmd get_throttled`. Aceita `.tflite` e `.onnx`, com carregamento `sequential` (menos RAM) ou `resident`.
- **Modelo para teste:** `scripts/exportar_modelo_onnx.py --seed 42 --policy ALWAYS3` exporta o modelo atual e cria o registro para o benchmark.
- **No Pi:** `./oio.sh raspberry --modelos models/gondar_multiclass_ALWAYS3_seed42.registro.json --orcamento-ms 2000 --orcamento-mib 1200` (os orçamentos são exemplos; defina os reais com a equipe).

## F. Recorte do disco óptico (glaucoma)

- **Por quê:** 81% dos erros das três sementes são glaucoma ↔ normal, e 200 glaucomas foram chamados de normal. A vista de glaucoma era a imagem inteira, onde o disco ocupa cerca de 1/50 da área.
- **Detector:** `src/optic_disc.py` reimplementa o notebook da dupla (Aleffy e JP): brilho + vasos (black-hat no verde), reflexos excluídos, raio por Otsu, recorte de 4 diâmetros de disco na resolução nativa, CLAHE-LAB 1,5, 224 px. Parâmetros em `config/recorte_disco.json`.
- **Validação no REFUGE (máscaras de especialista):** `oio.bat detector_disco`. Em 150 imagens: 95,3% de acerto (centro a menos de 0,5 DD), mediana 0,19 DD, ~97 ms por imagem. A confiança 2,5 não separa erros de acertos (100% "confiável"); o relatório agora calibra o limiar só em treino + validação (`limiares_confianca.csv`).
- **Etapa A (estudo de 4 pastas):** `src/disc_policies.py` cria `COMMON_DISCO`, `ALWAYS3_DISCO` e `HYBRID_DISCO` (troca só a vista de glaucoma; o HYBRID volta à imagem inteira quando o disco não é confiável). Comandos: `oio.bat recorte_disco --inspecionar` (sem treino) e `oio.bat recorte_disco --treinar --exigir-gpu` (6 políticas × 3 sementes, pareado).
- **Etapa B (glaucoma × normal no REFUGE):** `src/glaucoma_binary.py`, `oio.bat glaucoma_binario --exigir-gpu`. O limiar é escolhido só na validação para sensibilidade ≥ 0,95 (padrão) e o relatório traz a tabela de pontos de operação (0,90 / 0,95 / 0,98 / 1,0) com falsos negativos, falsos alarmes e IC95%.
- **Resultados e divisão v2 do REFUGE:** ver `relatorios/18_resultados_recorte_disco.md`. A validação oficial do REFUGE tem rótulos de glaucoma incorretos no `labels.csv` local; a divisão v2 a descarta.
- **Proteção:** `tests/test_fingerprint_guard.py` falha se algum dos 5 arquivos da impressão digital v1 mudar.

## Outras correções

- **Hash do split dependia do fim de linha.** O Git salva os CSV com LF e o Windows os extrai com CRLF. A procedência foi gravada no Windows, então em Linux ou no Raspberry Pi o programa dizia que o split "foi alterado". `read_split` agora aceita o mesmo conteúdo com LF ou CRLF.
- **Pi 5 → Pi 4:** README, protocolo e notebook 08 agora citam o Raspberry Pi 4 Model B de 2 GB.

## O que ainda depende da equipe

- Treinar as sementes 43 e 44 (horas na CPU).
- Rodar o benchmark no Raspberry Pi 4.
- Rótulos de presença e ausência por doença, IDs de paciente e base externa (perguntas 1 a 4 do `relatorios/09`).
- Validar o controle de qualidade com avaliação humana.
