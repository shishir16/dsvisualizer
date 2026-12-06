"""Read-only Qt table model backed by a pandas DataFrame."""

from __future__ import annotations

import pandas as pd
from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PyQt6.QtGui import QClipboard, QGuiApplication


def _cell_text(value) -> str:
    if pd.isna(value):
        return ""
    return str(value)


class DataFrameTableModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._df = pd.DataFrame()

    def set_dataframe(self, df: pd.DataFrame) -> None:
        self.beginResetModel()
        self._df = df.copy() if df is not None else pd.DataFrame()
        self.endResetModel()

    def dataframe(self) -> pd.DataFrame:
        return self._df

    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._df)

    def columnCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._df.columns)

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        if role == Qt.ItemDataRole.DisplayRole:
            return _cell_text(self._df.iat[index.row(), index.column()])
        return None

    def flags(self, index: QModelIndex):
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        return Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled

    def headerData(self, section: int, orientation: Qt.Orientation, role=Qt.ItemDataRole.DisplayRole):
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            if section < 0 or section >= len(self._df.columns):
                return None
            col_name = str(self._df.columns[section])
            return f"{section + 1}: {col_name}"
        if section < 0 or section >= len(self._df):
            return None
        return str(section + 1)

    def copy_cell_to_clipboard(self, row: int, col: int) -> bool:
        if row < 0 or col < 0 or row >= len(self._df) or col >= len(self._df.columns):
            return False
        text = _cell_text(self._df.iat[row, col])
        QGuiApplication.clipboard().setText(text, QClipboard.Mode.Clipboard)
        return True