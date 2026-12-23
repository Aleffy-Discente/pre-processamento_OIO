# AGENTS.md: src

Herda o `AGENTS.md` da raiz. Código reutilizável, importado pelos scripts e pelos testes.

- **Impressão digital v1:** `architecture_compare.py`, `adaptive.py`, `preprocessing.py`, `quality.py` e `gondar_multiclass_train.py` não mudam (`tests/test_fingerprint_guard.py`). Comportamento novo vai num módulo novo que os importa.
- Um módulo por estudo ou tema (`multibase.py`, `glaucoma_binary.py`...). Antes de escrever, procure função que já faz o trabalho: limiar por sensibilidade e pontos de operação em `glaucoma_binary.py`, ambiente de treino em `training_environment.py`.
- Funções de pré-processamento nunca recebem o rótulo.
- Sem caminho absoluto, sem parâmetro fixo no código: caminhos chegam por argumento e parâmetros pelo `config/`.
- Seeds explícitas em toda função com aleatoriedade.
- Módulo novo ou função pública nova tem teste em `tests/test_<modulo>.py`, com imagens artificiais.
