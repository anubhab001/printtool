import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_installer_script_has_the_parts(tmp_path):
    spec = importlib.util.spec_from_file_location("make_installer", ROOT / "scripts" / "make_installer.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    text = mod.script(dist=tmp_path)
    for part in ("[Setup]", "[Files]", "[Icons]", "printer-icon.ico", "printtool-gui-windows.exe", "AppVersion="):
        assert part in text
