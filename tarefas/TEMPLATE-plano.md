---
id: PNN-<trilha>-<slug>     # igual ao nome da pasta
titulo: <título curto>
status: rascunho            # rascunho → aprovado → em-execucao → aguardando-treino → executado | abandonado
autor: <agente / modelo>
aprovado_por:               # preenchido só após "aprovado" do humano: <nome>, AAAA-MM-DD
branch: <trilha>/pNN-<slug>
data: AAAA-MM-DD
relatorio:                  # preenchido por /analisar: relatorios/NN_<tema>.md
---

# PNN: <título>

## 1. Objetivo e pergunta

<1 a 3 linhas: o que a tarefa produz e por quê. Cite o relatório ou decisão (Dnn) de origem.>

**Critério de leitura** (só `estudo`): se <resultado X>, então <conclusão ou próximo passo Y>; se <resultado Z>, então <W>.

## 2. Contexto lido

- `<arquivo §seção>`: <o que importa dele para este plano>

## 3. Escopo de arquivos

A execução cria ou altera só estes arquivos.

| Arquivo | Ação | Por quê |
|---|---|---|
| `<caminho>` | criar / alterar | <...> |

**Fora do escopo:** <o que fica para outra tarefa, inclusive o que conflita com regra inviolável>

## 4. Passos

Cada passo diz quem executa (agente ou humano) e termina numa verificação observável.

- [ ] **P1: <ação>** (agente). <o que fazer>. **Verificação:** <comando, contagem ou arquivo esperado>.
- [ ] **P2: <ação>** (agente). <...>. **Verificação:** <...>.

## 5. Treino (só `estudo`)

- **Comando:** `oio.bat <comando> --exigir-gpu`
- **Tempo estimado:** <minutos, com base em estudo parecido>
- **Saída esperada:** `results/<base>/<estudo>_vN/` com `RELATORIO.md`, `ambiente_treino_*.json` e <CSVs>
- **Sementes e políticas:** 42, 43, 44; <políticas>

## 6. Pendências e riscos

| Item | Efeito | Comportamento provisório |
|---|---|---|
| <pendência, risco de dados, VRAM...> | <passo afetado> | <o que fazer enquanto não decide> |

## 7. Verificação final

<Como o humano confere: `oio.bat testes`, piloto curto, arquivos esperados.>

## 8. Registro de execução

Preenchido por quem executa.

- **Verificações:** <passo → resultado>
- **Desvios:** <o que fugiu do plano e o que o humano decidiu>
- **Treino:** <commit dos resultados, duração, `finished_ok`>
- **Análise:** <relatório gerado e resposta ao critério de leitura>
