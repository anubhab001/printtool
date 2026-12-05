# printtool

Batch printing of PDF files, and of any other format the system can print, without a viewer or a print dialog, from a command line or a window. English and Bengali are included.

![printtool window with six files queued](docs/printtool-screenshot.png)

## Install

- The Windows installer is `printtool-setup-12.exe`.
- The portable executables are `printtool-gui-windows.exe` and the command line one, `printtool-cli-windows.exe`; settings stay beside the executable when a file named `portable` is there.
- From source, `pip install ".[gui]"` installs it; on Windows, `python scripts/fetch_sumatra.py` fetches SumatraPDF once.

## Usage

```
printtool print report.pdf invoice.pdf --printer "Office Printer" --copies 2 --duplex long_edge
printtool batch-folder ./to-print --recursive --paper A4
printtool list-printers
printtool-gui
```

Windows prints through [SumatraPDF](https://www.sumatrapdfreader.org/) (GPLv3, fetched separately); Linux and macOS print through CUPS.

## License

MIT. The printer icon is mono printer from openclipart.org (CC0).

Created with Anthropic's Claude.
