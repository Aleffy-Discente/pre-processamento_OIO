"""Congela a configuracao apos executada toda a exploracao."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.architecture_compare import load_arch_config,freeze_configuration
if __name__=='__main__':
 print(freeze_configuration(ROOT,load_arch_config(ROOT)))
