"""Main application window."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStatusBar,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from dsvisualizer.data_ops import apply_filter, remove_duplicates, sort_dataframe
from dsvisualizer.dialogs import FilterDialog, SortMultiColumnDialog
from dsvisualizer.io_loaders import (
    OPEN_FILTER,
    load_dataframe,
    write_csv,
    write_parquet,
    write_xlsx,
)
from dsvisualizer.table_model import DataFrameTableModel


class DataTableView(QTableView):
    def __init__(self, model: DataFrameTableModel, parent=None):
        super().__init__(parent)
        self._model = model
        self.setModel(model)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QTableView.SelectionBehavior.SelectItems)
        self.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(True)
        self.verticalHeader().setDefaultSectionSize(22)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)

    def _context_menu(self, pos) -> None:
        index = self.indexAt(pos)
        if not index.isValid():
            return
        menu = QMenu(self)
        copy_action = menu.addAction("Copy cell value")
        chosen = menu.exec(self.viewport().mapToGlobal(pos))
        if chosen == copy_action:
            self._copy_index(index)

    def _copy_index(self, index) -> None:
        self._model.copy_cell_to_clipboard(index.row(), index.column())

    def keyPressEvent(self, event) -> None:
        if event.matches(QKeySequence.StandardKey.Copy):
            index = self.currentIndex()
            if index.isValid():
                self._copy_index(index)
                event.accept()
                return
        super().keyPressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DataSet Visualizer")
        self.resize(1100, 700)

        self._source_path: Path | None = None
        self._source_format: str | None = None
        self._base_df = pd.DataFrame()
        self._view_df = pd.DataFrame()

        self._table_model = DataFrameTableModel(self)
        self._table = DataTableView(self._table_model, self)
        self._table.selectionModel().currentChanged.connect(self._update_cell_status)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._table)
        self.setCentralWidget(central)

        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._status.showMessage("Open a file to begin.")

        self._build_menus()

    def _build_menus(self) -> None:
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu("&File")
        open_act = QAction("&Open…", self)
        open_act.setShortcut(QKeySequence.StandardKey.Open)
        open_act.triggered.connect(self._open_file)
        file_menu.addAction(open_act)

        self._save_as_act = QAction("Save &As…", self)
        self._save_as_act.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self._save_as_act.triggered.connect(self._save_as)
        self._save_as_act.setEnabled(False)
        file_menu.addAction(self._save_as_act)

        file_menu.addSeparator()
        exit_act = QAction("E&xit", self)
        exit_act.setShortcut(QKeySequence.StandardKey.Quit)
        exit_act.triggered.connect(QApplication.instance().quit)
        file_menu.addAction(exit_act)

        data_menu = menu_bar.addMenu("&Data")
        self._filter_act = QAction("&Filter…", self)
        self._filter_act.triggered.connect(self._apply_filter_dialog)
        self._filter_act.setEnabled(False)
        data_menu.addAction(self._filter_act)

        self._reset_filters_act = QAction("&Reset view (reload from file)", self)
        self._reset_filters_act.triggered.connect(self._reset_view)
        self._reset_filters_act.setEnabled(False)
        data_menu.addAction(self._reset_filters_act)

        self._dedupe_act = QAction("Remove &duplicate rows", self)
        self._dedupe_act.triggered.connect(self._dedupe)
        self._dedupe_act.setEnabled(False)
        data_menu.addAction(self._dedupe_act)

        self._sort_act = QAction("&Sort…", self)
        self._sort_act.triggered.connect(self._sort_dialog)
        self._sort_act.setEnabled(False)
        data_menu.addAction(self._sort_act)

        convert_menu = menu_bar.addMenu("&Convert / Export")
        self._conv_sas_xlsx = QAction("SAS7BDAT → XLSX…", self)
        self._conv_sas_xlsx.triggered.connect(lambda: self._convert_export("sas7bdat", "xlsx"))
        convert_menu.addAction(self._conv_sas_xlsx)

        self._conv_sas_parquet = QAction("SAS7BDAT → Parquet…", self)
        self._conv_sas_parquet.triggered.connect(lambda: self._convert_export("sas7bdat", "parquet"))
        convert_menu.addAction(self._conv_sas_parquet)

        self._conv_sas_csv = QAction("SAS7BDAT → CSV…", self)
        self._conv_sas_csv.triggered.connect(lambda: self._convert_export("sas7bdat", "csv"))
        convert_menu.addAction(self._conv_sas_csv)

        self._conv_parquet_xlsx = QAction("Parquet → XLSX…", self)
        self._conv_parquet_xlsx.triggered.connect(lambda: self._convert_export("parquet", "xlsx"))
        convert_menu.addAction(self._conv_parquet_xlsx)

        self._conv_xlsx_parquet = QAction("XLSX → Parquet…", self)
        self._conv_xlsx_parquet.triggered.connect(lambda: self._convert_export("xlsx", "parquet"))
        convert_menu.addAction(self._conv_xlsx_parquet)

        help_menu = menu_bar.addMenu("&Help")
        about_act = QAction("&About", self)
        about_act.triggered.connect(self._about)
        help_menu.addAction(about_act)

        self._update_convert_menu_state()

    def _set_data_enabled(self, enabled: bool) -> None:
        for act in (
            self._save_as_act,
            self._filter_act,
            self._reset_filters_act,
            self._dedupe_act,
            self._sort_act,
        ):
            act.setEnabled(enabled)
        self._update_convert_menu_state()

    def _update_convert_menu_state(self) -> None:
        fmt = self._source_format
        self._conv_sas_xlsx.setEnabled(fmt == "sas7bdat")
        self._conv_sas_parquet.setEnabled(fmt == "sas7bdat")
        self._conv_sas_csv.setEnabled(fmt == "sas7bdat")
        self._conv_parquet_xlsx.setEnabled(fmt == "parquet")
        self._conv_xlsx_parquet.setEnabled(fmt == "xlsx")

    def _refresh_table(self) -> None:
        self._table_model.set_dataframe(self._view_df)
        rows, cols = len(self._view_df), len(self._view_df.columns)
        path_part = f" — {self._source_path.name}" if self._source_path else ""
        self._status.showMessage(f"{rows:,} rows × {cols:,} columns{path_part} (read-only)")

    def _update_cell_status(self, current, _previous) -> None:
        if not current.isValid():
            return
        row = current.row() + 1
        col = current.column() + 1
        base = self._status.currentMessage().split(" | Cell")[0]
        self._status.showMessage(f"{base} | Cell row {row}, column {col}")

    def _open_file(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(self, "Open dataset", "", OPEN_FILTER)
        if not path_str:
            return
        path = Path(path_str)
        try:
            df, fmt = load_dataframe(path)
        except Exception as exc:
            QMessageBox.critical(self, "Open failed", str(exc))
            return
        self._source_path = path
        self._source_format = fmt
        self._base_df = df
        self._view_df = df.copy()
        self._refresh_table()
        self._set_data_enabled(True)
        self.setWindowTitle(f"DataSet Visualizer — {path.name}")

    def _reset_view(self) -> None:
        if self._base_df.empty and self._source_path is None:
            return
        self._view_df = self._base_df.copy()
        self._refresh_table()

    def _apply_filter_dialog(self) -> None:
        if self._view_df.empty:
            return
        dlg = FilterDialog(list(self._view_df.columns.astype(str)), self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            return
        try:
            self._view_df = apply_filter(
                self._view_df,
                dlg.selected_column(),
                dlg.selected_operator(),  # type: ignore[arg-type]
                dlg.filter_value(),
            )
        except Exception as exc:
            QMessageBox.warning(self, "Filter", str(exc))
            return
        self._refresh_table()

    def _dedupe(self) -> None:
        before = len(self._view_df)
        self._view_df = remove_duplicates(self._view_df)
        removed = before - len(self._view_df)
        self._refresh_table()
        QMessageBox.information(self, "Duplicates", f"Removed {removed:,} duplicate row(s).")

    def _sort_dialog(self) -> None:
        cols = list(self._view_df.columns.astype(str))
        dlg = SortMultiColumnDialog(cols, self)
        if dlg.exec() != dlg.DialogCode.Accepted:
            return
        asc = dlg.ascending()
        sort_cols = dlg.sort_columns()
        try:
            self._view_df = sort_dataframe(
                self._view_df,
                sort_cols,
                [asc] * len(sort_cols),
            )
        except Exception as exc:
            QMessageBox.warning(self, "Sort", str(exc))
            return
        self._refresh_table()

    def _save_as(self) -> None:
        if self._view_df.empty:
            return
        filters = (
            "CSV (*.csv);;Parquet (*.parquet);;Excel (*.xlsx);;All files (*.*)"
        )
        path_str, selected = QFileDialog.getSaveFileName(
            self,
            "Save As",
            "",
            filters,
        )
        if not path_str:
            return
        path = Path(path_str)
        ext = path.suffix.lower()
        if not ext and selected:
            if "parquet" in selected.lower():
                ext = ".parquet"
            elif "xlsx" in selected.lower():
                ext = ".xlsx"
            else:
                ext = ".csv"
            path = path.with_suffix(ext)
        try:
            if ext == ".csv":
                write_csv(self._view_df, path)
            elif ext == ".parquet":
                write_parquet(self._view_df, path)
            elif ext in (".xlsx", ".xls"):
                write_xlsx(self._view_df, path)
            else:
                QMessageBox.warning(self, "Save As", f"Unsupported extension: {ext}")
                return
        except Exception as exc:
            QMessageBox.critical(self, "Save As failed", str(exc))
            return
        QMessageBox.information(self, "Save As", f"Saved to:\n{path}")

    def _convert_export(self, required_source: str, target: str) -> None:
        if self._source_format != required_source:
            QMessageBox.information(
                self,
                "Convert",
                f"Open a {required_source} file first, or use Save As for the current view.",
            )
            return
        ext_map = {"csv": ".csv", "parquet": ".parquet", "xlsx": ".xlsx"}
        ext = ext_map[target]
        filters = f"{target.upper()} (*{ext})"
        default = ""
        if self._source_path:
            default = str(self._source_path.with_suffix(ext))
        path_str, _ = QFileDialog.getSaveFileName(self, f"Export to {target.upper()}", default, filters)
        if not path_str:
            return
        path = Path(path_str)
        if path.suffix.lower() != ext:
            path = path.with_suffix(ext)
        try:
            if target == "csv":
                write_csv(self._view_df, path)
            elif target == "parquet":
                write_parquet(self._view_df, path)
            else:
                write_xlsx(self._view_df, path)
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Export", f"Exported to:\n{path}")

    def _about(self) -> None:
        QMessageBox.about(
            self,
            "About DataSet Visualizer",
            "DataSet Visualizer\n\n"
            "Read-only viewer for CSV, Parquet, XLSX, and SAS7BDAT files.\n"
            "Filter, sort, deduplicate, copy cells, and Save As to a new file.\n"
            "The opened file is never overwritten.",
        )

    def closeEvent(self, event) -> None:
        event.accept()