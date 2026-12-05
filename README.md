# printtool

Batch printing of PDF files, and of any other format the system can print, without a viewer or a print dialog, from a command line or a window. English and Bengali are included.

![printtool window with six files queued](docs/printtool-screenshot.png)

## Install

- Windows: Installer: [printtool-setup-12.exe](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-setup-12.exe); Portable: [printtool-gui-windows.exe](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-gui-windows.exe) and the command line [printtool-cli-windows.exe](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-cli-windows.exe).
- Debian and Ubuntu: [printtool_12_amd64.deb](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool_12_amd64.deb), installed with `sudo apt install ./printtool_12_amd64.deb`.
- Fedora: [printtool-12-1.x86_64.rpm](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-12-1.x86_64.rpm), installed with `sudo dnf install ./printtool-12-1.x86_64.rpm`.
- Linux executables: [printtool-gui-ubuntu](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-gui-ubuntu) and [printtool-ubuntu](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-ubuntu); [printtool-gui-fedora](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-gui-fedora) and [printtool-fedora](https://github.com/anubhab001/printtool/releases/download/Version-12/printtool-fedora).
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
