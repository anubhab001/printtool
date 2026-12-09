# printtool

Batch printing of PDF files, and of any other format the system can print, without a viewer or a print dialog, from a command line or a window. English and Bengali are included.

![printtool window with six files queued](docs/printtool-screenshot.png)

## Install

- Windows: Installer: [printtool-setup-13.exe](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-setup-13.exe); Portable: [printtool-gui-windows.exe](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-windows.exe) and the command line [printtool-cli-windows.exe](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-cli-windows.exe).
- Debian and Ubuntu: [printtool_13_amd64.deb](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool_13_amd64.deb), installed with `sudo apt install ./printtool_13_amd64.deb`.
- Fedora: [printtool-13-1.x86_64.rpm](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-13-1.x86_64.rpm), installed with `sudo dnf install ./printtool-13-1.x86_64.rpm`.
- Linux executables: [printtool-gui-ubuntu](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-ubuntu) and [printtool-ubuntu](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-ubuntu); [printtool-gui-fedora](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-fedora) and [printtool-fedora](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-fedora).
- Linux arm64: [printtool_13_arm64.deb](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool_13_arm64.deb), installed with `sudo apt install ./printtool_13_arm64.deb`.
- Linux arm64, Fedora: [printtool-13-1.aarch64.rpm](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-13-1.aarch64.rpm), installed with `sudo dnf install ./printtool-13-1.aarch64.rpm`.
- AppImage: [printtool-gui-13-x86_64.AppImage](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-13-x86_64.AppImage) and [printtool-gui-13-aarch64.AppImage](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-13-aarch64.AppImage); `chmod +x` it, then run it.
- Linux arm64 executables: [printtool-gui-arm64](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-gui-arm64) and [printtool-arm64](https://github.com/anubhab001/printtool/releases/download/Version-13/printtool-arm64).
- From source: `pip install ".[gui]"`; on Windows, `python scripts/fetch_sumatra.py` fetches SumatraPDF once.

## Usage

```
printtool print report.pdf invoice.pdf --printer "Office Printer" --copies 2 --duplex long_edge
printtool batch-folder ./to-print --recursive --paper A4
printtool list-printers
printtool-gui
```

Windows prints through [SumatraPDF](https://www.sumatrapdfreader.org/) (GPLv3, fetched separately); Linux and macOS print through CUPS.

## License

MIT.

## Acknowledgement

The printer icon is mono printer from openclipart.org (CC0).

Created with Anthropic's Claude.
