# 17. Recorte do disco óptico para glaucoma

**Data:** 15/12/2026. Desenho: `docs/superpowers/specs/2026-12-15-recorte-disco-glaucoma-design.md`.

## D11. Priorizar o recorte do disco e medir pela sensibilidade

- **Evidência:** nas sementes 42/43/44, 81% dos erros são glaucoma ↔ normal (relatório 16). O detector reimplementado acerta o disco em 95,3% de 150 imagens do REFUGE (mediana 0,19 DD); os 7 erros incluem 3 a ~3,5–3,9 DD (alvo trocado por reflexo ou borda) e 4 a ~0,6 DD (recorte ainda contém o disco com margem de 4 DD).
- **Decisão:** testar o recorte em duas etapas. A: políticas `_DISCO` no estudo de 4 pastas, pareadas com as atuais. B: binário glaucoma × normal no REFUGE com limiar por sensibilidade (padrão 0,95). Os 5 arquivos da impressão digital v1 não mudam.
- **Achado:** o limiar de confiança 2,5 do notebook não separa erros de acertos (erros com confiança 3,0–4,2, mediana dos acertos 4,6). Calibrar em treino + validação do REFUGE antes de usar `HYBRID_DISCO` com o fallback.
- **Critério:** adotar o recorte se reduzir os falsos negativos de glaucoma nas três sementes sem piorar o F1 macro das outras classes além do ruído entre sementes (~0,5 ponto).

Os resultados da Etapa A e da Etapa B entram aqui depois do treino na GPU.
