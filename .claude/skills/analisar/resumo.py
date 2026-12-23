"""Resumo dos resultados de treino mais recentes (usado pela skill /analisar).

Uso (na raiz do repositorio):
    .venv\\Scripts\\python.exe .claude/skills/analisar/resumo.py                 # estudo mais recente
    .venv\\Scripts\\python.exe .claude/skills/analisar/resumo.py results/multibase/v1
    .venv\\Scripts\\python.exe .claude/skills/analisar/resumo.py --listar        # so lista os estudos

So le arquivos. Nao altera nada em results/.
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / 'results'
RELATORIOS = ROOT / 'relatorios'

pd.set_option('display.width', 220)
pd.set_option('display.max_columns', 40)
pd.set_option('display.max_rows', 200)


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def estudos():
    """Pastas de estudo: as que tem ambiente_treino_*.json ou RELATORIO.md, da mais nova para a mais velha."""
    pastas = {p.parent for p in RESULTS.rglob('ambiente_treino_*.json')}
    pastas |= {p.parent for p in RESULTS.rglob('RELATORIO*.md')}
    pastas = {p for p in pastas if 'seed_' not in p.as_posix()}

    def mtime(p):
        return max(f.stat().st_mtime for f in p.iterdir() if f.is_file())

    return sorted(pastas, key=mtime, reverse=True), mtime


def relatorios_que_citam(pasta: Path):
    alvo = rel(pasta)
    achou = []
    for md in sorted(RELATORIOS.glob('[0-9][0-9]_*.md')):
        if alvo in md.read_text(encoding='utf-8', errors='ignore'):
            achou.append(md.name)
    return achou


def listar(n=8):
    pastas, mtime = estudos()
    print('## Estudos em results/ (mais recente primeiro)\n')
    for p in pastas[:n]:
        quando = pd.Timestamp(mtime(p), unit='s').strftime('%d/%m/%Y %H:%M')
        citado = relatorios_que_citam(p)
        estado = ('ja relatado em ' + ', '.join(citado)) if citado else 'SEM relatorio numerado'
        print(f'- {rel(p)}  ({quando})  -> {estado}')
    ultimo = sorted(RELATORIOS.glob('[0-9][0-9]_*.md'))[-1]
    print(f'\nUltimo relatorio numerado: relatorios/{ultimo.name}')
    return pastas


def ambiente(pasta: Path):
    arquivos = sorted(pasta.glob('ambiente_treino_*.json'))
    if not arquivos:
        print('Sem ambiente_treino_*.json (estudo sem treino ou antigo).')
        return
    for a in arquivos:
        d = json.loads(a.read_text(encoding='utf-8'))
        dur = d.get('duration_s')
        dur = f'{dur / 60:.0f} min' if dur else 'nao informado'
        ok = d.get('finished_ok')
        print(f'- {a.name}: finished_ok={ok}, inicio={d.get("started_utc")}, duracao={dur}, '
              f'gpu={d.get("gpu_name") or "CPU"}, sementes={d.get("seeds")}, '
              f'tarefas={d.get("tasks", "-")}, torch={d.get("torch")}')
        if ok is not True:
            print('  ALERTA: o treino NAO terminou com sucesso; os numeros podem estar incompletos.')


def sementes(pasta: Path):
    encontradas = sorted({p.name for p in pasta.rglob('seed_*') if p.is_dir()})
    print('Pastas de semente:', ', '.join(encontradas) if encontradas else 'nenhuma')


def comparar_politicas(media, desvio, chaves, metrica):
    """Diferenca entre politicas x desvio entre sementes, por grupo."""
    grupo = [c for c in chaves if c != 'policy']
    linhas = []
    for k, g in media.groupby(grupo) if grupo else [((), media)]:
        d = desvio.loc[g.index, metrica]
        amplitude = g[metrica].max() - g[metrica].min()
        melhor = g.loc[g[metrica].idxmax(), 'policy']
        linhas.append({**dict(zip(grupo, k if isinstance(k, tuple) else (k,))),
                       'melhor': melhor, f'amplitude_{metrica}': round(amplitude, 4),
                       'maior_desvio_sementes': round(d.max(), 4),
                       'leitura': 'empate (amplitude <= desvio)' if amplitude <= d.max() else 'diferenca acima do ruido'})
    print(pd.DataFrame(linhas).to_string(index=False))


def pontos_de_operacao(pasta: Path):
    arq = pasta / 'pontos_de_operacao.csv'
    if not arq.exists():
        return False
    df = pd.read_csv(arq)
    chaves = [c for c in ('task', 'fold', 'policy', 'target') if c in df.columns]
    metricas = [c for c in ('test_auc', 'test_sens', 'test_spec', 'val_sens', 'val_spec', 'fn', 'fp') if c in df.columns]
    g = df.groupby(chaves)[metricas]
    media, desvio = g.mean(), g.std(ddof=1).fillna(0)
    media['n_seeds'] = df.groupby(chaves)['seed'].nunique()
    media['auc_sd'] = desvio['test_auc']
    alvo = 0.95 if 'target' in df.columns and (df['target'] == 0.95).any() else None

    print(f'\n## Pontos de operacao ({rel(arq)}): media de {df["seed"].nunique()} sementes'
          + (f', alvo de sensibilidade {alvo}' if alvo else ''))
    tab = media.reset_index()
    if alvo:
        tab = tab[tab['target'] == alvo]
    print(tab.round(3).to_string(index=False))

    print('\n## Politicas: diferenca x ruido entre sementes (test_auc)')
    m = media.reset_index()
    s = desvio.reset_index()
    if alvo:
        idx = m['target'] == alvo
        m, s = m[idx], s[idx]
    comparar_politicas(m, s, [c for c in chaves if c != 'target'], 'test_auc')

    print('\n## Alertas')
    tipos = {
        'AUC < 0,55 (nivel do acaso)': [],
        'especificidade < 0,10 (o limiar marca quase todos como doentes)': [],
        'sensibilidade cai > 0,10 da validacao para o teste (limiar nao se transfere)': [],
        'desvio de AUC entre sementes > 0,05 (instavel)': [],
    }
    chaves_tipos = list(tipos)
    for (_, r) in tab.iterrows():
        nome = '/'.join(str(r[c]) for c in chaves if c != 'target')
        if r.get('test_auc', 1) < 0.55:
            tipos[chaves_tipos[0]].append(f'{nome} {r["test_auc"]:.3f}')
        if 'test_spec' in r and r['test_spec'] < 0.10:
            tipos[chaves_tipos[1]].append(f'{nome} {r["test_spec"]:.3f}')
        if 'val_sens' in r and 'test_sens' in r and r['val_sens'] - r['test_sens'] > 0.10:
            tipos[chaves_tipos[2]].append(f'{nome} {r["val_sens"]:.2f}->{r["test_sens"]:.2f}')
        if r.get('auc_sd', 0) > 0.05:
            tipos[chaves_tipos[3]].append(f'{nome} {r["auc_sd"]:.3f}')
    if 'target_reached_val' in df.columns:
        falhou = df[~df['target_reached_val'].astype(bool)]
        if len(falhou):
            print(f'- {len(falhou)} linhas em que a validacao nao atingiu o alvo de sensibilidade.')
    for tipo, itens in tipos.items():
        if itens:
            print(f'- {tipo}: ' + '; '.join(itens))
    if not any(tipos.values()):
        print('- nenhum')
    return True


def metricas_gerais(pasta: Path):
    arq = pasta / 'metrics_overall.csv'
    if not arq.exists():
        return False
    df = pd.read_csv(arq)
    if 'split' in df.columns:
        df = df[df['split'] == 'test']
    chaves = [c for c in ('task', 'policy') if c in df.columns]
    metricas = [c for c in df.select_dtypes('number').columns if c not in ('seed', 'n')]
    g = df.groupby(chaves)[metricas]
    media, desvio = g.mean(), g.std(ddof=1).fillna(0)
    print(f'\n## Metricas gerais no teste ({rel(arq)}): media (desvio) de {df["seed"].nunique()} sementes')
    tab = media.round(4).astype(str) + ' (' + desvio.round(4).astype(str) + ')'
    print(tab.reset_index().to_string(index=False))
    if 'macro_f1' in metricas:
        print('\n## Politicas: diferenca x ruido entre sementes (macro_f1)')
        comparar_politicas(media.reset_index(), desvio.reset_index(), chaves, 'macro_f1')
    pc = pasta / 'metrics_per_class.csv'
    if pc.exists():
        d = pd.read_csv(pc)
        if 'split' in d.columns:
            d = d[d['split'] == 'test']
        cls = next((c for c in ('source_class', 'class', 'label', 'classe') if c in d.columns), None)
        if cls and 'recall' in d.columns:
            print(f'\n## Recall por classe no teste ({rel(pc)}): media das sementes')
            print(d.groupby(['policy', cls])['recall'].mean().round(3).unstack(cls).to_string())
            if 'fn' in d.columns:
                print(f'\n## Falsos negativos por classe (media por semente)')
                print(d.groupby(['policy', cls])['fn'].mean().round(1).unstack(cls).to_string())
    return True


def historicos(pasta: Path):
    arqs = sorted(pasta.rglob('training_history.csv'))
    if not arqs:
        return
    linhas = []
    for a in arqs:
        h = pd.read_csv(a)
        col = next((c for c in ('validation_macro_f1', 'validation_auc', 'val_auc', 'validation_loss') if c in h.columns), None)
        if col is None or h.empty:
            continue
        melhor = h[col].idxmin() if 'loss' in col else h[col].idxmax()
        linhas.append({'execucao': rel(a.parent), 'epocas': len(h), 'melhor_epoca': int(h.loc[melhor, 'epoch']),
                       col: round(h.loc[melhor, col], 4)})
    if not linhas:
        return
    t = pd.DataFrame(linhas)
    print(f'\n## Historicos de treino: {len(t)} execucoes')
    no_fim = t[t['melhor_epoca'] == t['epocas']]
    no_inicio = t[t['melhor_epoca'] <= 1]
    print(f'- melhor epoca = ultima em {len(no_fim)} execucoes (pode faltar epoca)')
    print(f'- melhor epoca = 1 em {len(no_inicio)} execucoes (pode nao ter aprendido)')
    if len(t) <= 12:
        print(t.to_string(index=False))


def outros_csvs(pasta: Path):
    print('\n## Outros CSVs na raiz do estudo')
    for c in sorted(pasta.glob('*.csv')):
        if c.name in ('all_predictions.csv', 'pontos_de_operacao.csv', 'metrics_overall.csv'):
            continue
        try:
            n = sum(1 for _ in c.open(encoding='utf-8')) - 1
        except UnicodeDecodeError:
            n = '?'
        print(f'- {c.name} ({n} linhas)')


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('pasta', nargs='?', help='pasta do estudo em results/ (padrao: a mais recente)')
    ap.add_argument('--listar', action='store_true', help='so lista os estudos')
    a = ap.parse_args()

    pastas = listar()
    if a.listar:
        return
    pasta = (ROOT / a.pasta).resolve() if a.pasta else pastas[0]
    if not pasta.is_dir():
        sys.exit(f'Pasta nao encontrada: {a.pasta}')

    print(f'\n# Estudo analisado: {rel(pasta)}\n')
    ambiente(pasta)
    sementes(pasta)
    achou = pontos_de_operacao(pasta)
    achou = metricas_gerais(pasta) or achou
    historicos(pasta)
    outros_csvs(pasta)
    if not achou:
        print('\nSem pontos_de_operacao.csv nem metrics_overall.csv: leia o RELATORIO.md e os CSVs acima.')


if __name__ == '__main__':
    main()
