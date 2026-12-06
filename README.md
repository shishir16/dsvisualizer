# DataSet Visualizer (dsvisualizer)

A read-only, Excel-like desktop app for viewing tabular datasets in **CSV**, **Parquet**, **XLSX**, and **SAS7BDAT** formats. Built with **PyQt6** and **pandas**.

## Features

- Open and browse datasets in a grid with **row numbers** (vertical header) and **column index + name** (horizontal header).
- **Read-only**: the opened file is never saved in place; use **Save As** to export the current view to a new file.
- **Filter** rows by column with operators: `=`, `!=`, `>`, `>=`, `<`, `<=`, `like` (`%` wildcards).
- **Remove duplicate** rows from the current view.
- **Sort** by one or more columns (drag to reorder in the sort dialog).
- **Copy** the selected cell with **Ctrl+C** or right-click → *Copy cell value*.
- **Convert / export** (from the matching open file type):
  - SAS7BDAT → XLSX, Parquet, CSV
  - Parquet → XLSX
  - XLSX → Parquet

Filters, sorting, and deduplication apply to the **current view** only. **Reset view** reloads data from the originally opened file.

## Requirements

- Python 3.10+ (3.11+ recommended)
- See [requirements.txt](requirements.txt)

## Install and run (development)

```bash
python -m venv venv
# Windows
venv\Scripts\activate
pip install -r requirements.txt
python -m dsvisualizer.main
```

## Build Windows `.exe` (PyInstaller)

From the project root:

```bat
scripts\build_exe.bat
```

Or PowerShell:

```powershell
.\scripts\build_exe.ps1
```

Output: `dist\DataSetVisualizer\DataSetVisualizer.exe` (distribute the whole `DataSetVisualizer` folder).

## Project layout

```
dsvisualizer/
  dsvisualizer/       # application package
    main.py           # entry point
    main_window.py    # UI
    io_loaders.py     # load / save formats
    data_ops.py       # filter, sort, dedupe
    table_model.py    # Qt table model
    dialogs.py        # filter & sort dialogs
  scripts/
    build_exe.ps1
    build_exe.bat
  requirements.txt
  LICENSE
  README.md
```

## License

[MIT](LICENSE)