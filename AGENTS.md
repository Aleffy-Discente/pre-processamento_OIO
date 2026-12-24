# AGENTS.md: pre-processamento_OIO

Contexto-raiz para agentes de IA (Claude Code, Codex, Cursor, Copilot, ChatGPT) e para quem entra no projeto. Cada pasta principal tem um `AGENTS.md` com as regras locais: leia o da pasta antes de criar ou alterar arquivos nela. Em conflito, **o mais específico vence**, exceto nas Regras invioláveis (§3), que valem em todo o repositório.

## 1. O projeto

Prova de conceito de pré-processamento de retinografias para o OIO+ (Retina em Foco): uma etapa comum e três caminhos específicos (retinopatia diabética, glaucoma, DMRI). Compara as políticas **COMMON**, **HYBRID** e **ALWAYS3** e as variantes `_DISCO` (recorte do disco óptico). Equipamento-alvo: **Raspberry Pi 4 Model B, 2 GB**. Pesquisa exploratória: nada aqui serve para decisão clínica.

Estado atual e resultados: [relatorios/README.md](relatorios/README.md) (fonte única; não duplique o estado aqui). Instalação e comandos: [README.md](README.md).

## 2. Mapa

```
AGENTS.md, CLAUDE.md     regras (este arquivo) e resumo para o Claude Code
oio.bat, oio.sh          ponto de entrada único (scripts/oio.py)
src/                     código reutilizável
scripts/                 um .py por tarefa
config/                  parâmetros de cada estudo (JSON)
tests/                   unittest com imagens artificiais
results/<base>/<estudo>_vN/   saídas geradas pelos scripts
relatorios/              relatórios numerados para a equipe
docs/                    métodos, desenhos de estudo e guias
tarefas/                 uma pasta por tarefa: plano aprovado e registros
data/                    metadados versionados; imagens fora do Git
.claude/skills/          skills do projeto (§5)
notebooks/               exploração e figuras (limpe as saídas antes do commit)
```

## 3. Regras invioláveis

1. **Impressão digital v1:** não edite `src/architecture_compare.py`, `src/adaptive.py`, `src/preprocessing.py`, `src/quality.py` nem `src/gondar_multiclass_train.py` (`tests/test_fingerprint_guard.py`). Para mudar comportamento, crie um módulo novo que os use.
2. **Sem rótulo no pré-processamento:** nenhuma função de processamento recebe o rótulo da doença ou escolhe filtro com base nele.
3. **Limiar só na validação:** limiares e escolha de modelo usam só a validação; o teste é olhado uma vez, no fim.
4. **Sem vazamento:** divisão por paciente, câmera ou origem quando a base permitir; quase-duplicatas não cruzam treino e teste.
5. **Sem rótulos nem números inventados:** não preencha diagnóstico a partir de nome de pasta nem complete metadados por suposição. Sem a informação, escreva "não informado".
6. **Privacidade:** não publique retinografias, caminhos identificáveis ou figuras com imagens clínicas. Imagens nunca entram no Git.
7. **Três sementes:** conclusão sobre políticas exige as sementes 42, 43 e 44.
8. **Decisão registrada:** mudança de método, política adotada ou critério de leitura entra em `relatorios/09_decisoes_e_perguntas_abertas.md` (formato `Dnn`). O agente propõe; quem decide é o humano.

## 4. Convenções

- **Idioma:** português do Brasil em conversa, documentação, commits e PRs. Código, nomes de arquivo e saídas de script ficam sem acentos.
- **Datas:** ISO (`2026-12-23`) em nomes de arquivo e cabeçalhos YAML; DD/MM/AAAA no texto dos relatórios.
- **Python:** `.venv\Scripts\python.exe` (3.14, torch com CUDA). Testes: `oio.bat testes`.
- **Branches:** `<trilha>/pNN-<slug>` a partir de `main`, ligada à tarefa (ex.: `estudo/p03-glaucoma-airogs`). Sem tarefa: `<trilha>/<descricao-curta>`. Trilhas em `tarefas/AGENTS.md`. Não use o prefixo `claude/`.
- **Commits:** Conventional Commits em português, com a trilha como escopo: `feat(estudo): ...`, `fix(codigo): ...`, `docs(analise): relatorio 20 ...`. Cite a tarefa no corpo (`Tarefa: P03`).
- **PR:** um por assunto (código de um estudo, ou um relatório). Resultados de treino vão em commit próprio do humano.
- **Treinos longos rodam na GPU do humano** (RTX 4050, 6 GB). O agente entrega o comando exato e o tempo esperado; pode rodar piloto curto ou `--help` para verificar.

## 5. Como trabalhar

1. Identifique a trilha e leia o `AGENTS.md` das pastas que vai tocar.
2. **Código, script ou estudo novo** segue três etapas:
   - `/planejar <descrição>`: escreve só `tarefas/PNN-<trilha>-<slug>/AAAA-MM-DD-plano.md`.
   - O humano revisa e diz **"aprovado"** na conversa (ou pede ajustes). Só então o agente preenche `aprovado_por` e `status: aprovado`.
   - `/executar-plano PNN`: implementa só os arquivos do escopo. Qualquer desvio para e volta ao humano.
3. **Vai direto, sem plano:** correção de uma linha, edição de um único documento e `/analisar`.
4. Depois do treino: `/analisar` escreve o relatório numerado e fecha a tarefa.
5. Ao terminar qualquer trabalho, informe: **o que mudou, como verificar, o que ficou em aberto**.
6. Pendência sem decisão (relatório 09): proponha opções com prós e contras; não decida.
7. Após `/analisar` proponha titulo e descrição do commit e PR no chat, não edite arquivos pra isso

| Skill | Quando usar |
|---|---|
| `/planejar <descrição>` | Antes de criar ou alterar código, scripts, configs ou testes |
| `/executar-plano <PNN>` | Depois que o humano aprovou o plano |
| `/analisar [pasta]` | Depois de rodar um treino: números, interpretação e relatório numerado |

Skill nova: `.claude/skills/<nome>/SKILL.md` (frontmatter `name` e `description`, passos em português com critério de pronto) e uma linha nesta tabela.

## 6. Leitura dos resultados

- Diferença entre políticas menor ou igual ao desvio entre sementes é **empate**.
- Em triagem, **falsos negativos** pesam mais que acurácia e F1; mostre FN ao lado da AUC.
- Teste em base externa vale mais que teste interno. No Gondar, a resolução está ligada ao rótulo (relatório 13).
- Considere o custo em relação ao COMMON e a viabilidade no Raspberry Pi.
- Separe **Observação**, **Interpretação**, **Hipótese** e **Proposta** (definições em `relatorios/README.md`).
