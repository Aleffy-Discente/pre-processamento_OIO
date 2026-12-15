"""Isolamento de filtros (Prioridade C do plano de melhoria).

Pergunta: a diferenca entre COMMON, HYBRID e ALWAYS3 vem do filtro em si ou da
regra que decide quando aplica-lo?

Politicas novas, todas sobre a MESMA etapa comum adaptativa (E05) do COMMON:

- ``ISO_<perfil>``: so o filtro especifico daquele perfil, SEMPRE aplicado
  (quando o campo retiniano e confiavel). As outras duas vistas ficam iguais ao COMMON.
- ``ISO_<perfil>_ADAPT``: o mesmo filtro, mas com a regra adaptativa do HYBRID.

Assim ``ISO_DR`` vs ``COMMON`` mede o efeito do CLAHE de RD, e ``ISO_DR`` vs
``ISO_DR_ADAPT`` mede so a regra de ativacao. Nenhuma politica recebe rotulo.

Este modulo NAO altera ``architecture_compare.py`` nem ``adaptive.py``: eles fazem
parte da impressao digital do estudo de quatro pastas e altera-los impediria
reaproveitar a semente 42.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .adaptive import common, specific
from .data import PROFILES
from .quality import review_reasons

ISOLATION_POLICIES = {}
for _p in PROFILES:
    ISOLATION_POLICIES[f'ISO_{_p.upper()}'] = (_p, False)
    ISOLATION_POLICIES[f'ISO_{_p.upper()}_ADAPT'] = (_p, True)
BASE_POLICIES = ('COMMON', 'HYBRID', 'ALWAYS3')


def evaluate_isolation(rgb, cfg, policy):
    """Mesmo formato de ``architecture_compare.evaluate_policy``."""
    if policy in BASE_POLICIES:
        from .architecture_compare import evaluate_policy
        return evaluate_policy(rgb, cfg, policy)
    if policy not in ISOLATION_POLICIES:
        raise ValueError('Politica de isolamento desconhecida: ' + str(policy))
    target, adaptive = ISOLATION_POLICIES[policy]
    start = perf_counter()
    state = common(rgb, cfg, 'E05')
    outputs = []
    for profile in PROFILES:
        t = perf_counter()
        if profile == target:
            image, actions = specific(state, cfg, profile, adaptive=adaptive)
        else:
            image, actions = state.image, []
        outputs.append(dict(profile=profile, image=image, specific_actions=tuple(actions),
                            branch_ms=(perf_counter() - t) * 1000, common_actions=tuple(state.actions)))
    return state, outputs, state.common_ms, (perf_counter() - start) * 1000


def module_fingerprint(root: Path):
    """Impressao digital propria, para cache e metadados do estudo de isolamento."""
    h = hashlib.sha256()
    for rel in ('src/filter_isolation.py', 'src/adaptive.py', 'src/preprocessing.py', 'src/quality.py',
                'src/architecture_compare.py', 'src/gondar_multiclass_train.py'):
        h.update(Path(root, rel).read_bytes())
    return 'iso_' + h.hexdigest()[:12]


def _masked_mad(a, b, mask):
    m = mask.astype(bool)
    if not m.any():
        return float('nan')
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16))[m].mean())


def activation_table(root: Path, cfg, frame: pd.DataFrame, policies=None, max_images=0):
    """Sem treino: frequencia de ativacao, saidas identicas e diferenca media de pixels.

    ``frame`` precisa das colunas ``image_id``, ``path`` e (opcional) ``source_class``/``split``.
    A classe so e copiada para a tabela de saida; nunca entra no processamento.
    """
    from .data import read_rgb
    policies = list(policies or ISOLATION_POLICIES)
    frame = frame.sort_values('image_id').reset_index(drop=True)
    if max_images:
        frame = frame.groupby('source_class', group_keys=False).head(max(1, max_images // 4)) \
            if 'source_class' in frame else frame.head(max_images)
    rows = []
    for item in frame.itertuples(index=False):
        rgb = read_rgb(Path(root) / item.path)
        state = common(rgb, cfg, 'E05')
        reasons = review_reasons(state.initial_flags)
        for policy in policies:
            _, outputs, _, total_ms = evaluate_isolation(rgb, cfg, policy)
            target = ISOLATION_POLICIES[policy][0]
            out = next(o for o in outputs if o['profile'] == target)
            rows.append(dict(image_id=item.image_id, source_class=getattr(item, 'source_class', ''),
                             split=getattr(item, 'split', ''), policy=policy, profile=target,
                             adaptive=ISOLATION_POLICIES[policy][1],
                             activated=bool(out['specific_actions']),
                             actions=';'.join(out['specific_actions']),
                             identical_to_common=bool(np.array_equal(out['image'], state.image)),
                             mean_abs_diff_vs_common=_masked_mad(out['image'], state.image, state.mask),
                             fov_reliable=bool(state.info['fov_reliable']),
                             review_reasons=';'.join(reasons), blur=bool(state.initial_flags.get('blur')),
                             dark=bool(state.initial_flags.get('dark')),
                             low_contrast=bool(state.current_flags.get('low_contrast')),
                             total_ms=total_ms))
    return pd.DataFrame(rows)


def summarize_activation(table: pd.DataFrame):
    g = table.groupby(['policy', 'profile', 'adaptive'])
    summary = g.agg(n_images=('image_id', 'nunique'), activation_rate=('activated', 'mean'),
                    identical_rate=('identical_to_common', 'mean'),
                    mean_abs_diff=('mean_abs_diff_vs_common', 'mean'),
                    median_ms=('total_ms', 'median')).reset_index()
    # Quando a regra adaptativa bloqueia o filtro, qual o motivo?
    blocked = table[table.adaptive & ~table.activated]
    reasons = (blocked.assign(reason=blocked.review_reasons.replace('', 'criterio_do_perfil_nao_atendido'))
               .groupby(['policy', 'reason']).size().rename('n').reset_index())
    by_class = (table.groupby(['policy', 'source_class']).activated.mean().rename('activation_rate')
                .reset_index()) if 'source_class' in table else pd.DataFrame()
    return summary, reasons, by_class


def run_activation_study(root: Path, out: Path, max_images=0, split='validation'):
    """Gera tabelas de ativacao usando a particao do estudo de quatro pastas."""
    from .architecture_compare import load_arch_config
    from .gondar_multiclass import load_settings, read_split
    root = Path(root).resolve()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = load_arch_config(root)
    settings = load_settings(root)
    frame = read_split(root, settings, check_files=False)
    if split != 'all':
        frame = frame[frame.split == split]
    table = activation_table(root, cfg, frame, max_images=max_images)
    summary, reasons, by_class = summarize_activation(table)
    table.to_csv(out / 'ativacao_por_imagem.csv', index=False)
    summary.to_csv(out / 'ativacao_resumo.csv', index=False)
    reasons.to_csv(out / 'ativacao_bloqueios.csv', index=False)
    by_class.to_csv(out / 'ativacao_por_classe_de_origem.csv', index=False)
    fmt = lambda df: df.to_string(index=False, float_format=lambda v: f'{v:.3f}') if len(df) else 'Nenhum.'
    lines = ['# Isolamento de filtros: frequencia de ativacao (sem treino)', '',
             f'Particao: {split}. Imagens: {table.image_id.nunique()}.', '',
             'ISO_X aplica so o filtro do perfil X, sempre; ISO_X_ADAPT usa a regra do HYBRID.',
             'As outras duas vistas sao identicas ao COMMON.', '',
             '## Resumo', '', fmt(summary), '',
             '## Por que a regra adaptativa nao aplicou o filtro', '', fmt(reasons), '',
             '## Ativacao por classe de origem (diagnostico de vies, NAO usada no processamento)', '',
             fmt(by_class), '',
             'Se a taxa de ativacao difere muito entre classes, o proprio filtro vira uma pista de origem.',
             'Proximo passo: `scripts/treinar_isolamento_filtros.py` treina estas politicas com a mesma rede.']
    (out / 'RELATORIO.md').write_text('\n'.join(lines), encoding='utf8')
    return dict(images=int(table.image_id.nunique()), output=str(out))


def train_isolation(root: Path, policies, seeds, epochs=None, weights=None, pilot=False, overwrite=False,
                    evaluator=None, known_policies=None, output_name='isolamento_filtros_v1', fingerprint=None):
    """Treina as politicas de isolamento com a MESMA rede, particao e hiperparametros.

    Reusa ``gondar_multiclass_train.train_policy`` trocando apenas a funcao que
    renderiza as vistas, para que a comparacao com COMMON seja pareada.
    """
    from . import gondar_multiclass_train as gt
    from .architecture_compare import load_arch_config
    from .gondar_multiclass import audit, select_pilot, load_settings, compare_predictions
    root = Path(root).resolve()
    evaluator = evaluator or evaluate_isolation
    known_policies = set(known_policies or (set(ISOLATION_POLICIES) | set(BASE_POLICIES)))
    settings = dict(load_settings(root))
    if epochs is not None:
        settings['epochs'] = int(epochs)
    if weights is not None:
        settings['pretrained'] = weights
    unknown = set(policies) - known_policies
    if unknown:
        raise ValueError('Politicas desconhecidas: ' + str(sorted(unknown)))
    frame, _, _, _ = audit(root, settings, check_files=True)
    if pilot:
        frame = select_pilot(frame, settings)
    cfg = load_arch_config(root)
    namespace = (fingerprint or module_fingerprint)(root)
    output = root / 'results/gondar' / output_name
    if pilot:
        output = output / 'pilot'
    output.mkdir(parents=True, exist_ok=True)
    original_render = gt.render_views

    def render(root_, row, policy, settings_, cfg_):
        from .data import read_rgb
        import cv2
        image = read_rgb(Path(root_) / row['path'])
        _, outputs, _, _ = evaluator(image, cfg_, policy)
        mapped = {o['profile']: o['image'] for o in outputs}
        size = int(settings_['input_size'])
        views = []
        for profile in settings_['view_order']:
            img = mapped[profile]
            interp = cv2.INTER_AREA if max(img.shape[:2]) > size else cv2.INTER_LINEAR
            views.append(cv2.resize(img, (size, size), interpolation=interp))
        return np.ascontiguousarray(np.stack(views, axis=0))

    gt.render_views = render
    try:
        preds = [gt.train_policy(root, frame, settings, cfg, p, int(s), output, namespace, overwrite=overwrite)
                 for s in seeds for p in policies]
    finally:
        gt.render_views = original_render
    predictions = pd.concat(preds, ignore_index=True)
    settings['policies'] = list(policies)
    if len(policies) >= 2:
        overall, per_class, matrices, deltas = compare_predictions(predictions, settings)
        overall.to_csv(output / 'metrics_overall.csv', index=False)
        per_class.to_csv(output / 'metrics_per_class.csv', index=False)
        deltas.to_csv(output / 'paired_delta_bootstrap.csv', index=False)
    predictions.to_csv(output / 'all_predictions.csv', index=False)
    (output / 'LEIA_ME.md').write_text(
        f'# {output_name} (exploratorio)\n\nMesma rede, particao e hiperparametros do estudo de quatro '
        'pastas; muda apenas o pre-processamento. Compare cada politica nova com a sua base '
        '(por exemplo ISO_X ou X_DISCO contra COMMON/HYBRID/ALWAYS3). O teste do Gondar ja foi consultado: resultados sao hipoteses, nao '
        'confirmacao.\n', encoding='utf8')
    return output
