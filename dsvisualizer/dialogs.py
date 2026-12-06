"""Dialogs for filter and sort."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from dsvisualizer.data_ops import OPERATORS


class FilterDialog(QDialog):
    def __init__(self, columns: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Filter rows")
        layout = QFormLayout(self)

        self.column_combo = QComboBox()
        self.column_combo.addItems(columns)
        layout.addRow("Field:", self.column_combo)

        self.operator_combo = QComboBox()
        self.operator_combo.addItems(list(OPERATORS))
        layout.addRow("Operator:", self.operator_combo)

        self.value_edit = QLineEdit()
        self.value_edit.setPlaceholderText("Use % as wildcard for Like")
        layout.addRow("Value:", self.value_edit)

        hint = QLabel("Operators =, !=, >, >=, <, <= compare numerically when possible.")
        hint.setWordWrap(True)
        layout.addRow(hint)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def selected_column(self) -> str:
        return self.column_combo.currentText()

    def selected_operator(self) -> str:
        return self.operator_combo.currentText()

    def filter_value(self) -> str:
        return self.value_edit.text()


class SortDialog(QDialog):
    def __init__(self, columns: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sort columns")
        self._columns = columns
        main = QVBoxLayout(self)

        main.addWidget(QLabel("Select columns in sort order (top = primary key):"))

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        for col in columns:
            QListWidgetItem(col, self.list_widget)
        main.addWidget(self.list_widget)

        btn_row = QHBoxLayout()
        up_btn = QPushButton("Move up")
        down_btn = QPushButton("Move down")
        up_btn.clicked.connect(self._move_up)
        down_btn.clicked.connect(self._move_down)
        btn_row.addWidget(up_btn)
        btn_row.addWidget(down_btn)
        btn_row.addStretch()
        main.addLayout(btn_row)

        self.ascending_check = QCheckBox("Ascending (uncheck for descending)")
        self.ascending_check.setChecked(True)
        main.addWidget(self.ascending_check)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        main.addWidget(buttons)

    def _move_up(self) -> None:
        row = self.list_widget.currentRow()
        if row <= 0:
            return
        item = self.list_widget.takeItem(row)
        self.list_widget.insertItem(row - 1, item)
        self.list_widget.setCurrentRow(row - 1)

    def _move_down(self) -> None:
        row = self.list_widget.currentRow()
        if row < 0 or row >= self.list_widget.count() - 1:
            return
        item = self.list_widget.takeItem(row)
        self.list_widget.insertItem(row + 1, item)
        self.list_widget.setCurrentRow(row + 1)

    def _on_accept(self) -> None:
        selected = [item.text() for item in self.list_widget.selectedItems()]
        if not selected:
            order = [self.list_widget.item(i).text() for i in range(self.list_widget.count())]
            selected = order[:1] if order else []
        if not selected:
            QMessageBox.warning(self, "Sort", "Select at least one column to sort.")
            return
        self._sort_columns = selected
        self.accept()

    def sort_columns(self) -> list[str]:
        return getattr(self, "_sort_columns", [])

    def ascending(self) -> bool:
        return self.ascending_check.isChecked()


class SortMultiColumnDialog(SortDialog):
    """Sort by ordered list: user reorders list then selects which to include."""

    def __init__(self, columns: list[str], parent=None):
        super().__init__(columns, parent)
        self.list_widget.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.list_widget.setDefaultDropAction(Qt.DropAction.MoveAction)

    def _on_accept(self) -> None:
        self._sort_columns = [
            self.list_widget.item(i).text() for i in range(self.list_widget.count())
        ]
        if not self._sort_columns:
            QMessageBox.warning(self, "Sort", "No columns available to sort.")
            return
        self.accept()