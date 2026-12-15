import unittest
from pathlib import Path

import importlib.util

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('oio', ROOT / 'scripts' / 'oio.py')
oio = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(oio)


class OioCli(unittest.TestCase):
    def test_every_alias_points_to_existing_script(self):
        for name, (script, _) in oio.COMMANDS.items():
            if script != '-m':
                self.assertTrue((ROOT / 'scripts' / f'{script}.py').is_file(), name)

    def test_alias_expands_fixed_args(self):
        self.assertEqual(oio.resolve(['sementes', '--exigir-gpu']),
                         ['scripts/gondar_multiclasse.py', '--seeds', '42', '43', '44', '--exigir-gpu'])

    def test_plain_script_name_falls_back(self):
        self.assertEqual(oio.resolve(['exportar_modelo_onnx', '--seed', '42']),
                         ['scripts/exportar_modelo_onnx.py', '--seed', '42'])

    def test_unknown_command(self):
        with self.assertRaises(SystemExit):
            oio.resolve(['nao_existe'])

    def test_tests_alias(self):
        self.assertEqual(oio.resolve(['testes'])[:3], ['-m', 'unittest', 'discover'])
