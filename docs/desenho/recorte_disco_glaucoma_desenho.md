# Design: recorte do disco óptico para glaucoma nas arquiteturas

**Data:** 15/12/2026. **Pedido por:** Aleffy (dupla com João Paulo, responsável pelo ramo de glaucoma). **Estado:** proposta para aprovação.

## Intenção

Na tarefa atual, o maior erro é dizer "normal" para quem tem glaucoma: 200 casos somando os 9 modelos, metade de todos os erros. Esse é o erro intolerável numa triagem. O caminho inverso (normal → glaucoma) é aceitável, porque só gera encaminhamento.

Hoje as três arquiteturas reduzem a imagem inteira para 224 px. Nesse tamanho, o disco óptico fica com cerca de 30 px. O documento da equipe ("Estratégia de Pré-processamento") já definiu o recorte do disco com margem, na resolução nativa, com CLAHE-LAB suave. A dupla escreveu um localizador de disco em notebook (`recorte disco optico.ipynb`). Este design leva esse método para dentro das arquiteturas e mede se ele reduz o falso negativo.

## Objetivos

1. Reimplementar no repositório o localizador e o recorte do notebook, sem depender dos módulos externos `padronizacao`, `camera` e `rd`.
2. **Etapa A:** criar as versões `_DISCO` de COMMON, HYBRID e ALWAYS3, em que a vista de glaucoma vira o recorte do disco. Comparar de forma pareada com as sementes 42, 43 e 44 já treinadas.
3. **Etapa B:** criar um modelo binário glaucoma × normal, imagem inteira versus recorte, com o limiar escolhido na validação para garantir uma sensibilidade mínima. O relatório mostra os falsos negativos e o custo em falsos alarmes.

## Fora do escopo

- Recorte da mácula para DMRI (é de outra dupla). O código fica preparado para receber outros recortes, mas não implementa esse.
- Segmentação de disco e escavação, e cálculo de vCDR (o notebook tem uma linha de base analítica; fica para depois).
- Implantação no Raspberry Pi. O benchmark existente pode medir depois.

## O que não pode acontecer

- Alterar os cinco arquivos da impressão digital do estudo v1 (`architecture_compare.py`, `adaptive.py`, `preprocessing.py`, `quality.py`, `gondar_multiclass_train.py`). As sementes já treinadas precisam continuar reproduzíveis.
- Escolher limiar, margem ou clip olhando o teste.
- A confiança do detector virar pista da classe. Se ele falhar muito mais em uma pasta do que em outra, a regra do HYBRID passa a "vazar" a classe. Isso precisa ser medido e relatado.
- Prometer sensibilidade clínica a partir das pastas do Gondar.

## Restrições

- Entrada da rede fixa em 224 × 224 (decisão da reunião de 10/12) e uma MobileNetV3-Small por vista, igual ao estudo atual.
- No Gondar, glaucoma só é comparável com normal no recorte de 512 × 512 (42 imagens de glaucoma no teste). Fora dele, a resolução entrega a classe.
- O Gondar não tem marcação de disco. A qualidade do detector só pode ser vista por inspeção visual, a não ser que a equipe tenha uma base com máscaras (REFUGE, ORIGA, Drishti-GS).
- Treino na GPU (RTX 4050): cerca de 11 minutos por semente para três políticas.

## Abordagens consideradas

| | O que é | Ganho | Custo |
| --- | --- | --- | --- |
| A | Recorte como vista de glaucoma no estudo de 4 pastas | Rápido e pareado com o que existe | Não controla o falso negativo diretamente |
| B | Binário glaucoma × normal no recorte, com limiar por sensibilidade | Responde à preocupação e segue o desenho em cascata da equipe | Poucas imagens de glaucoma comparáveis no Gondar |
| **C (escolhida)** | A primeiro, depois B, com o mesmo código de recorte | Aprende rápido com A e entrega B | Duas etapas de treino |

**Escolha de Aleffy:** C, com os módulos auxiliares do notebook reimplementados.

## Como funciona

### 1. Localizador de disco (`src/optic_disc.py`, novo)

Reimplementação fiel do notebook:

- **Padronização:** usa a máscara do campo retiniano que o repositório já calcula (`quality.fov_mask` / `prepare`) e trabalha num quadrado de 768 px, como no notebook.
- **Diâmetro de disco esperado:** ≈ diâmetro do campo ÷ 7 para 45° (regra do documento da equipe), proporcional para outros ângulos.
- **Nota de cada pixel:** z(brilho L suavizado) + 0,5 × z(densidade de vasos suavizada). Vasos por *black-hat* no canal verde. Reflexos (L muito alto e saturação baixa) ficam excluídos. Borda do campo erodida.
- **Raio:** limiarização de Otsu no canal vermelho ao redor do centro, aceita se estiver entre 0,3 e 0,75 DD; senão, DD/2.
- **Confiança:** valor da nota no centro; `disco_confiavel` quando ≥ 2,5 (valor do notebook).
- **Recorte:** quadrado de 4 DD centrado no disco, **tirado da imagem na resolução original** (coordenadas reprojetadas), com borda refletida quando passa do campo, redimensionado para 224. CLAHE-LAB com clip 1,5, como no notebook.

### 2. Políticas da Etapa A (`src/disc_policies.py`, novo)

As vistas de RD e DMRI ficam idênticas às da política-base. Só a vista de glaucoma muda:

| Política | Vista de glaucoma |
| --- | --- |
| `COMMON_DISCO` | Recorte do disco da imagem COMMON, sem CLAHE (isola o efeito do recorte). |
| `ALWAYS3_DISCO` | Recorte + CLAHE-LAB, sempre. |
| `HYBRID_DISCO` | Recorte + CLAHE-LAB quando `disco_confiavel`; senão, a vista de glaucoma do HYBRID atual (imagem inteira). |

O treino reaproveita o mesmo mecanismo do isolamento de filtros: mesma rede, mesmo split, mesmos hiperparâmetros, resultados em `results/gondar/recorte_disco_v1/`. Sementes 42, 43 e 44 na GPU, com `--exigir-gpu`.

**Antes do treino**, um comando sem rede (`--inspecionar`) gera:
- uma folha de contato com recortes de 12 imagens por classe, para a dupla conferir visualmente;
- a taxa de `disco_confiavel` por classe de pasta e por resolução (verificação de vazamento);
- tempo do localizador por imagem.

**Relatório da Etapa A:** F1 macro e recall de glaucoma por semente, diferença pareada contra a política-base (COMMON_DISCO × COMMON etc.), recall de glaucoma no recorte 512 × 512 e contagem de glaucoma → normal.

### 3. Etapa B: binário com limiar por sensibilidade (`src/glaucoma_binary.py`, novo)

- **Dados principais: REFUGE** (`C:\Users\aleff\Downloads\COMPET\dataset\refuge`). São 1.200 imagens com rótulo **clínico** de glaucoma (inclui campo visual e OCT), partições oficiais de 400 (treino Zeiss; validação e teste Canon), 40 glaucomas em cada. Sem ID de paciente. Não há sobreposição com o Gondar (nenhuma resolução em comum com o glaucoma do Gondar). Usa-se o split oficial: treino para treinar, validação para escolher o limiar, teste uma única vez. Com 40 positivos no teste, o IC95% da sensibilidade fica com cerca de ±10 pontos; o relatório diz isso.
- **Dados secundários (exploratórios):** qualquer manifesto com `image_id, path, patient_id (ou grupo), split, confirmed_glaucoma`. Para o Gondar, um gerador cria esse manifesto só com as pastas normal e glaucoma em 512 × 512, mantendo o split atual e marcado como **exploratório, rótulo de pasta** (exceção explícita à regra D03, registrada no relatório).
- **Comparação:** imagem inteira (COMMON) × recorte (`COMMON_DISCO` e `ALWAYS3_DISCO`), mesma MobileNetV3-Small com 1 saída, mesmas sementes.
- **Limiar:** escolhido **só na validação**, como o maior limiar que dá sensibilidade ≥ alvo. Aleffy definiu que "quanto maior a sensibilidade, melhor", então o padrão é **0,95**. Como cada ponto a mais de sensibilidade custa falsos alarmes, o relatório traz uma tabela de pontos de operação (alvos 0,90, 0,95, 0,98 e 1,00), cada um com o limiar escolhido na validação e, no teste, sensibilidade, especificidade, falsos negativos e falsos alarmes, com IC95% por bootstrap de grupo. A equipe escolhe o ponto de operação pela tabela, sem refazer o treino.
- **Perda:** entropia cruzada com peso maior para glaucoma (proporção inversa, igual ao estudo atual). Nada de ajuste fino de peso olhando o teste.

### 4. Validação do detector no REFUGE

As máscaras do REFUGE (0 = escavação, 128 = disco, 255 = fundo) dão o centro e o diâmetro reais do disco nas 1.200 imagens. `scripts/avaliar_detector_disco.py` compara o localizador com elas e calcula a porcentagem de centros a menos de 0,5 DD da marcação. É o critério do Experimento 1 do documento da equipe. Também mede o erro do raio e a taxa de `disco_confiavel`, e gera uma folha com os piores casos. Esta etapa vem **antes** das Etapas A e B: se o detector errar muito, o limiar de confiança é ajustado aqui (só com treino e validação do REFUGE), nunca no teste.

## Testes

- Localizador encontra o disco em uma retina sintética (círculo claro com vasos convergindo) dentro de 0,5 DD, e ignora um reflexo mais claro desenhado longe dele.
- O recorte sai sempre em 224 × 224 × 3 `uint8`, inclusive com o disco junto da borda do campo.
- Nas políticas `_DISCO`, as vistas de RD e DMRI são idênticas às da política-base.
- Com `disco_confiavel` falso, `HYBRID_DISCO` devolve a vista do HYBRID atual.
- Escolha de limiar: na validação, a sensibilidade fica ≥ alvo, e o limiar nunca usa o teste.
- Os cinco arquivos da impressão digital não mudam (um teste compara os hashes).

## Calls que eu fiz (podem ser corrigidas)

- Recorte de 4 DD para classificação (padrão do notebook), em vez de 2,5 DD, que o notebook usa para segmentação.
- `COMMON_DISCO` sem CLAHE, para separar o efeito do recorte do efeito do realce.
- Alvo padrão de sensibilidade de 0,95, com a tabela de pontos de operação de 0,90 a 1,00.
- Etapa B com REFUGE como base principal e Gondar 512 × 512 como exploratória.
- Ordem: detector no REFUGE → Etapa A (Gondar) → Etapa B (REFUGE).

## Perguntas em aberto para a equipe

1. **Respondida:** REFUGE disponível localmente. Entra na validação do detector (seção 4) e como base principal da Etapa B.
2. **Respondida:** sensibilidade o mais alta possível. Padrão 0,95, com tabela de pontos de operação.
