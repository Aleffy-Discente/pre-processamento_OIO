"""Ponto de entrada unico do projeto: `oio.bat <comando> [opcoes]` (Windows) ou `./oio.sh <comando>`.

Qualquer `scripts/<nome>.py` tambem pode ser chamado pelo nome. Use `oio ajuda` para a lista.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFUGE_PADRAO = str(Path.home() / 'Downloads' / 'COMPET' / 'dataset' / 'refuge')

# comando: (script em scripts/ sem .py, argumentos fixos, descricao)
TABLE = {
    'testes': ('-m', ['unittest', 'discover', '-s', 'tests'], 'roda todos os testes'),
    'gondar': ('gondar_multiclasse', [], 'estudo de 4 pastas do Gondar (aceita --seeds, --policies...)'),
    'sementes': ('gondar_multiclasse', ['--seeds', '42', '43', '44'], 'treina/reaproveita as sementes 42, 43 e 44 e consolida'),
    'consolidar': ('gondar_multiclasse', ['--somente-comparar'], 'so consolida as sementes ja treinadas'),
    'piloto': ('gondar_multiclasse', ['--piloto', '--epochs', '2'], 'piloto rapido do estudo de 4 pastas'),
    'auditar_gondar': ('gondar_multiclasse', ['--auditar', '--checar-imagens'], 'confere split, arquivos e procedencia'),
    'gondar_512': ('treinar_gondar_512', [], 'controle so com imagens 512 x 512'),
    'vazamento': ('auditar_vazamento', [], 'quase-duplicatas entre treino e teste'),
    'vieses': ('auditar_vieses_gondar', [], 'auditoria de resolucao e vieses do Gondar'),
    'auditar_rotulos': ('auditar_rotulos_glaucoma', [], 'rotulos opostos em fotos do mesmo olho, por base'),
    'base_externa': ('auditar_base_externa', [], 'valida o manifesto de uma base externa'),
    'isolar_filtros': ('isolar_filtros', [], 'efeito de cada filtro isolado (--ativacao ou --treinar)'),
    'detector_disco': ('avaliar_detector_disco', ['--refuge', REFUGE_PADRAO], 'valida o detector do disco no REFUGE'),
    'recorte_disco': ('recorte_disco', [], 'Etapa A do recorte do disco (--inspecionar ou --treinar)'),
    'glaucoma_binario': ('treinar_glaucoma_binario', [], 'Etapa B: glaucoma x normal no REFUGE'),
    'multibase': ('estudo_multibase', [], 'COMMON x HYBRID x ALWAYS3 por doenca, testando em bases nao vistas'),
    'glaucoma_generalizacao': ('glaucoma_generalizacao', [], 'por que o glaucoma nao generaliza: dentro x fora da base, recorte e aumento'),
    'disco_teto': ('disco_teto', [], 'teto do disco optico: detector atual x disco marcado a mao (--marcar, --conferir...)'),
    'efficientnet': ('efficientnet', [], 'EfficientNet-B0 x MobileNetV3-Small nas tres doencas (--piloto, --retomar)'),
    'retinopatia_aptos': ('retinopatia_aptos', [], 'retinopatia com o APTOS, treino com graus e 512 px (--auditar, --piloto, --retomar)'),
    'glaucoma_lag': ('glaucoma_lag', [], 'glaucoma com o LAG, recorte do disco e duas entradas (--auditar, --marcar, --escala, --piloto...)'),
    'efeito_filtros': ('efeito_filtros', [], 'os filtros ajudam? GEOMETRY x HYBRID x ALWAYS3, foto boa e piorada (--conferir-p04, --piloto, --retomar)'),
    'arquiteturas': ('comparar_arquiteturas', ['--subset', 'exploration', '--max-images', '4'], 'amostra da comparacao de arquiteturas'),
    'arquiteturas_completo': ('comparar_arquiteturas', ['--subset', 'exploration', '--max-images', '0'], 'comparacao de arquiteturas completa'),
    'congelar': ('congelar_arquiteturas', [], 'congela a configuracao escolhida na exploracao'),
    'verificar': ('comparar_arquiteturas', ['--subset', 'check', '--max-images', '0'], 'roda a verificacao com a configuracao congelada'),
    'pareado': ('run_paired', ['--subset', 'exploration', '--max-images', '8', '--preview'], 'experimento pareado antigo (amostra)'),
    'pareado_completo': ('run_paired', ['--subset', 'exploration', '--max-images', '0', '--preview'], 'experimento pareado antigo (completo)'),
    'diagnostico': ('treinar_diagnostico', [], 'estudo diagnostico (precisa de rotulos confirmados)'),
    'template_diagnostico': ('criar_template_diagnostico', [], 'gera o modelo de manifesto diagnostico'),
    'raspberry': ('benchmark_raspberry', [], 'benchmark no Raspberry Pi 4'),
}
COMMANDS = {k: (v[0], v[1]) for k, v in TABLE.items()}


def usage() -> str:
    lines = ['Uso: oio <comando> [opcoes]', '']
    lines += [f'  {k:<22} {v[2]}' for k, v in TABLE.items()]
    lines += ['', 'Tambem aceita o nome de qualquer scripts/<nome>.py. Opcoes extras vao para o script.']
    return '\n'.join(lines)


def resolve(argv):
    """Converte `comando args...` nos argumentos do Python (sem o executavel)."""
    if not argv or argv[0] in ('ajuda', '-h', '--help'):
        sys.exit(usage())
    name, rest = argv[0], list(argv[1:])
    if name in COMMANDS:
        script, fixed = COMMANDS[name]
        if script == '-m':
            return ['-m', *fixed, *rest]
        if name == 'detector_disco' and '--refuge' in rest:
            fixed = []
        return [f'scripts/{script}.py', *fixed, *rest]
    if (ROOT / 'scripts' / f'{name}.py').is_file() and name != 'oio':
        return [f'scripts/{name}.py', *rest]
    sys.exit(f'Comando desconhecido: {name}\n\n{usage()}')


def main():
    args = resolve(sys.argv[1:])
    sys.exit(subprocess.call([sys.executable, *args], cwd=ROOT))


if __name__ == '__main__':
    main()
