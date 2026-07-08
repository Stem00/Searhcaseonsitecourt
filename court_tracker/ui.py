import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QLineEdit,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QMessageBox, QDialog, QFormLayout, QAbstractItemView)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QFont, QColor, QPalette

import db
import scraper
from datetime import datetime

class AddCaseDialog(QDialog):
    def __init__(self, parent=None, case_id=None, title="", comment="", url=""):
        super().__init__(parent)
        self.case_id = case_id
        self.setWindowTitle("Добавить дело" if not case_id else "Редактировать дело")
        self.resize(400, 200)

        layout = QFormLayout()

        self.title_input = QLineEdit(title)
        self.comment_input = QLineEdit(comment)
        self.url_input = QLineEdit(url)

        layout.addRow("Название:", self.title_input)
        layout.addRow("Комментарий:", self.comment_input)
        layout.addRow("Ссылка (URL):", self.url_input)

        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.cancel_btn)

        layout.addRow(btn_layout)
        self.setLayout(layout)

    def get_data(self):
        return (self.title_input.text().strip(),
                self.comment_input.text().strip(),
                self.url_input.text().strip())

class MainWindow(QMainWindow):
    check_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Судебный трекер (ГАС Правосудие)")
        self.resize(900, 600)
        self.setup_ui()
        self.apply_theme()

    def apply_theme(self):
        # Apply a "medium" neutral color theme
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(240, 240, 245))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(245, 245, 250))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.Text, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.Button, QColor(220, 220, 230))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(30, 30, 30))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(100, 150, 200))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        self.setPalette(palette)

        self.setStyleSheet("""
            QTableWidget {
                gridline-color: #d0d0d5;
                border: 1px solid #d0d0d5;
                border-radius: 4px;
            }
            QHeaderView::section {
                background-color: #e0e0e8;
                padding: 4px;
                border: 1px solid #d0d0d5;
                font-weight: bold;
            }
            QPushButton {
                background-color: #e0e0e8;
                border: 1px solid #c0c0c8;
                border-radius: 4px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #d0d0d8;
            }
        """)

    def setup_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        layout = QVBoxLayout()

        # Toolbar
        toolbar_layout = QHBoxLayout()

        self.add_btn = QPushButton("Добавить дело")
        self.add_btn.clicked.connect(self.add_case)

        self.edit_btn = QPushButton("Редактировать")
        self.edit_btn.clicked.connect(self.edit_case)

        self.delete_btn = QPushButton("Удалить")
        self.delete_btn.clicked.connect(self.delete_case)

        self.refresh_btn = QPushButton("Обновить все сейчас")
        self.refresh_btn.clicked.connect(self.check_requested.emit)

        toolbar_layout.addWidget(self.add_btn)
        toolbar_layout.addWidget(self.edit_btn)
        toolbar_layout.addWidget(self.delete_btn)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(self.refresh_btn)

        layout.addLayout(toolbar_layout)

        # Table
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Название", "Комментарий", "Текущий статус", "Дата заседания", "Обновлено"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.hideColumn(0) # Hide ID column

        layout.addWidget(self.table)

        main_widget.setLayout(layout)

    def load_data(self, cases):
        self.table.setRowCount(0)
        for i, case in enumerate(cases):
            self.table.insertRow(i)
            self.table.setItem(i, 0, QTableWidgetItem(str(case['id'])))
            self.table.setItem(i, 1, QTableWidgetItem(case['title']))
            self.table.setItem(i, 2, QTableWidgetItem(case['comment']))
            self.table.setItem(i, 3, QTableWidgetItem(case['last_status']))
            self.table.setItem(i, 4, QTableWidgetItem(case['last_date']))
            self.table.setItem(i, 5, QTableWidgetItem(case['last_checked']))

            # Store full case data in the first item
            self.table.item(i, 0).setData(Qt.ItemDataRole.UserRole, case)

    def get_selected_case(self):
        selected = self.table.selectedItems()
        if not selected:
            return None
        row = selected[0].row()
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def add_case(self):
        dialog = AddCaseDialog(self)
        if dialog.exec():
            title, comment, url = dialog.get_data()
            if not title or not url:
                QMessageBox.warning(self, "Ошибка", "Название и ссылка обязательны!")
                return
            db.add_case(title, comment, url)
            self.refresh_requested()

    def edit_case(self):
        case = self.get_selected_case()
        if not case:
            QMessageBox.information(self, "Внимание", "Выберите дело для редактирования")
            return

        dialog = AddCaseDialog(self, case['id'], case['title'], case['comment'], case['url'])
        if dialog.exec():
            title, comment, url = dialog.get_data()
            if not title or not url:
                QMessageBox.warning(self, "Ошибка", "Название и ссылка обязательны!")
                return
            db.update_case_details(case['id'], title, comment, url)
            self.refresh_requested()

    def delete_case(self):
        case = self.get_selected_case()
        if not case:
            QMessageBox.information(self, "Внимание", "Выберите дело для удаления")
            return

        reply = QMessageBox.question(self, "Удаление", f"Удалить дело '{case['title']}'?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            db.delete_case(case['id'])
            self.refresh_requested()

    def refresh_requested(self):
        # Local UI refresh from DB
        cases = db.get_all_cases()
        self.load_data(cases)
