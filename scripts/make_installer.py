"""Windows installer for printtool: writes an Inno Setup script (dist/installer/printtool.iss) and, when Inno Setup's ISCC.exe is found, compiles it to dist/installer/printtool-setup-<version>.exe.

    python scripts/make_installer.py          # needs dist/printtool-gui-windows.exe (and the CLI exe, if built)

The installer puts the GUI exe in Program Files, adds a Start menu entry with the tool's own icon, an uninstaller, and (optional task) a desktop icon. The settings stay in the user's folder (no `portable` file is installed); the portable build is the bare exe with a file named `portable` beside it.

One script per tool, alike: Only the TOOL block below changes.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = {
    "name": "printtool",
    "title": "printtool",
    "exe": "printtool-gui-windows.exe",  # the main program, in dist/
    "extra_exes": ["printtool-cli-windows.exe"],  # optional: shipped when built
    "icon": "printtool/gui/assets/printer-icon.ico",
    "publisher": "printtool",
    "url": "",
    "associations": [],  # (extension, description) pairs for tools that open files
}


def version() -> str:
    text = (ROOT / "printtool" / "__init__.py").read_text(encoding="utf-8")
    return text.split("=", 1)[1].strip().strip("\"'")


def script(tool: dict = TOOL, dist: Path | None = None) -> str:
    dist = dist or ROOT / "dist"
    name = tool["name"]
    lines = [
        "[Setup]",
        rf"AppName={tool['title']}",
        rf"AppVersion={version()}",
        rf"AppPublisher={tool['publisher']}",
        rf"DefaultDirName={{autopf}}\{name}",
        rf"DefaultGroupName={tool['title']}",
        rf"UninstallDisplayIcon={{app}}\{name}.exe",
        rf"SetupIconFile={ROOT / tool['icon']}",
        rf"OutputDir={dist / 'installer'}",
        rf"OutputBaseFilename={name}-setup-{version()}",
        "Compression=lzma2",
        "SolidCompression=yes",
        "PrivilegesRequired=lowest",
        "PrivilegesRequiredOverridesAllowed=dialog",
    ]
    if tool["associations"]:
        lines.append("ChangesAssociations=yes")
    lines += [
        "",
        "[Tasks]",
        'Name: "desktopicon"; Description: "Desktop icon"; Flags: unchecked',
        "",
        "[Files]",
        rf'Source: "{dist / tool["exe"]}"; DestDir: "{{app}}"; DestName: "{name}.exe"; Flags: ignoreversion',
    ]
    for extra in tool["extra_exes"]:
        if (dist / extra).is_file():
            lines.append(f'Source: "{dist / extra}"; DestDir: "{{app}}"; DestName: "{name}-cli.exe"; Flags: ignoreversion')
    lines += [
        "",
        "[Icons]",
        rf'Name: "{{group}}\{tool["title"]}"; Filename: "{{app}}\{name}.exe"',
        rf'Name: "{{autodesktop}}\{tool["title"]}"; Filename: "{{app}}\{name}.exe"; Tasks: desktopicon',
        "",
        "[Run]",
        rf'Filename: "{{app}}\{name}.exe"; Description: "{tool["title"]} started after the installation"; Flags: nowait postinstall skipifsilent',
    ]
    if tool["associations"]:
        lines += ["", "[Registry]"]
        for ext, desc in tool["associations"]:
            key = f"{name}.{ext}"
            lines += [
                rf'Root: HKA; Subkey: "Software\Classes\.{ext}"; ValueType: string; ValueData: "{key}"; Flags: uninsdeletevalue',
                rf'Root: HKA; Subkey: "Software\Classes\{key}"; ValueType: string; ValueData: "{desc}"; Flags: uninsdeletekey',
                rf'Root: HKA; Subkey: "Software\Classes\{key}\shell\open\command"; ValueType: string; ValueData: """{{app}}\{name}.exe"" ""%1"""',
            ]
    return "\n".join(lines) + "\n"


def main() -> int:
    dist = ROOT / "dist"
    if not (dist / TOOL["exe"]).is_file():
        print(f"{dist / TOOL['exe']} is missing: build it first (pyinstaller printtool-gui-windows.spec)")
        return 1
    out = dist / "installer"
    out.mkdir(parents=True, exist_ok=True)
    iss = out / f"{TOOL['name']}.iss"
    iss.write_text(script(), encoding="utf-8")
    print("wrote", iss)
    iscc = shutil.which("ISCC") or next((str(p) for p in (Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"), Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"), Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe") if p.is_file()), None)
    if not iscc:
        print("Inno Setup (ISCC.exe) is not installed: install it, then run this again to compile the script")
        return 0
    return subprocess.call([iscc, str(iss)])


if __name__ == "__main__":
    sys.exit(main())
