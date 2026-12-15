"""Os 5 arquivos da impressao digital v1 nao podem mudar: mudar invalida o reaproveitamento das sementes."""
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V1 = {
    'src/architecture_compare.py': '70da47d6e7f32fcf61661e01bb14f19df73ac710c0d4d01623117f5731f6b4e6',
    'src/adaptive.py': '7ccc7f3efce73a1a722c2473eb80fab75872a8f9553e8b57c1afa7bb790eeaa3',
    'src/preprocessing.py': '64eb95046340667ac7a51c0152f8aa4532d94d4ffbcf5ec19ab890a44538821a',
    'src/quality.py': '02176152789cc468283eba080a0bc0b400e91a6bff9b1c4ff0e3d8e962350b50',
    'src/gondar_multiclass_train.py': 'fc655900567f778c6c9aa9a99e58519ab320a7ec17bc7a75d566ab91c6c6e5de',
}


class FingerprintGuard(unittest.TestCase):
    def test_v1_files_unchanged(self):
        for rel, expected in V1.items():
            data = (ROOT / rel).read_bytes().replace(b'\r\n', b'\n')
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected,
                             f'{rel} mudou: isso quebra o reaproveitamento das sementes 42/43/44 (relatorios/09, D07).')


if __name__ == '__main__':
    unittest.main()
