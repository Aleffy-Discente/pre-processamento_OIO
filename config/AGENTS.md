# AGENTS.md: config

Herda o `AGENTS.md` da raiz. Um JSON por estudo (`<estudo>.json`), lido pelo script correspondente.

- Parâmetro de estudo (sementes, políticas, épocas, alvos de sensibilidade, resolução, divisão) mora aqui, não no código.
- Mudou um parâmetro que altera resultados: crie versão nova do estudo (pasta de saída `_vN` nova), não reaproveite a anterior.
- Caminho absoluto pessoal só em `dataset_root`, e o script deve aceitar `--dados` para sobrepor. Não espalhe esse caminho em outros campos.
- Sementes padrão `[42, 43, 44]`; alvo principal de sensibilidade 0,95.
- JSON sem comentários: explique os campos no `--help` do script ou no desenho do estudo em `docs/desenho/`.
