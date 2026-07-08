import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QLineEdit,
                             QTreeWidget, QTreeWidgetItem, QHeaderView,
                             QMessageBox, QDialog, QFormLayout, QAbstractItemView,
                             QTabWidget, QComboBox)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QFont, QColor, QPalette

import db
import scraper
from datetime import datetime

class AddCaseDialog(QDialog):
    def __init__(self, parent=None, case_id=None, title="", comment="", url="", parent_id=None, link_type=None, all_cases=None):
        super().__init__(parent)
        self.case_id = case_id
        self.setWindowTitle("Добавить дело" if not case_id else "Редактировать дело")
        self.resize(450, 250)

        layout = QFormLayout()

        self.title_input = QLineEdit(title)
        self.comment_input = QLineEdit(comment)
        self.url_input = QLineEdit(url)

        layout.addRow("Название:", self.title_input)
        layout.addRow("№ дела:", self.comment_input)
        layout.addRow("Ссылка (URL):", self.url_input)

        # Dropdowns for linked cases
        self.parent_combo = QComboBox()
        self.parent_combo.addItem("Нет связи", None)

        self.parent_map = {}
        if all_cases:
            for c in all_cases:
                # Do not allow linking to self or to children to avoid cycles simply (we'll just exclude self)
                if c['id'] != self.case_id:
                    self.parent_combo.addItem(c['title'], c['id'])
                    self.parent_map[c['id']] = c

        if parent_id and parent_id in self.parent_map:
            index = self.parent_combo.findData(parent_id)
            if index >= 0:
                self.parent_combo.setCurrentIndex(index)

        self.link_type_combo = QComboBox()
        self.link_types = ["Апелляция", "Кассация", "Надзор", "Частная жалоба"]
        self.link_type_combo.addItem("Нет")
        self.link_type_combo.addItems(self.link_types)

        if link_type in self.link_types:
            self.link_type_combo.setCurrentText(link_type)

        layout.addRow("Связано с:", self.parent_combo)
        layout.addRow("Тип связи:", self.link_type_combo)

        # Enable/Disable link_type based on parent selection
        self.parent_combo.currentIndexChanged.connect(self._update_link_type_state)
        self._update_link_type_state()

        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.accept)
        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.save_btn)
        btn_layout.addWidget(self.cancel_btn)

        layout.addRow(btn_layout)
        self.setLayout(layout)

    def _update_link_type_state(self):
        has_parent = self.parent_combo.currentData() is not None
        self.link_type_combo.setEnabled(has_parent)
        if not has_parent:
            self.link_type_combo.setCurrentIndex(0)
        elif has_parent and self.link_type_combo.currentIndex() == 0:
            self.link_type_combo.setCurrentIndex(1) # Default to first link type if empty

    def get_data(self):
        selected_parent = self.parent_combo.currentData()
        selected_link_type = self.link_type_combo.currentText() if selected_parent else None

        return (self.title_input.text().strip(),
                self.comment_input.text().strip(),
                self.url_input.text().strip(),
                selected_parent,
                selected_link_type)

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
            QTreeWidget {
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

        main_layout = QVBoxLayout()

        # Tabs
        self.tabs = QTabWidget()
        self.active_tab = QWidget()
        self.archive_tab = QWidget()
        self.tabs.addTab(self.active_tab, "Активные дела")
        self.tabs.addTab(self.archive_tab, "Архив")

        main_layout.addWidget(self.tabs)
        main_widget.setLayout(main_layout)

        # Build Active Tab
        self.build_active_tab()

        # Build Archive Tab
        self.build_archive_tab()

        self.tabs.currentChanged.connect(self.refresh_requested)

    def _create_tree(self):
        tree = QTreeWidget()
        tree.setColumnCount(6)
        tree.setHeaderLabels(["ID", "Название", "№ дела", "Текущий статус", "Дата заседания", "Обновлено"])
        tree.header().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        tree.hideColumn(0) # Hide ID column
        tree.setSortingEnabled(True)
        return tree

    def build_active_tab(self):
        layout = QVBoxLayout()

        # Toolbar
        toolbar_layout = QHBoxLayout()

        self.add_btn = QPushButton("Добавить дело")
        self.add_btn.clicked.connect(self.add_case)

        self.edit_btn = QPushButton("Редактировать")
        self.edit_btn.clicked.connect(self.edit_case)

        self.archive_btn = QPushButton("📦 В архив")
        self.archive_btn.clicked.connect(self.archive_case)

        self.delete_btn = QPushButton("Удалить")
        self.delete_btn.clicked.connect(self.delete_case)

        self.refresh_btn = QPushButton("Обновить все сейчас")
        self.refresh_btn.clicked.connect(self.check_requested.emit)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Все", "Предстоящие", "Прошедшие"])
        self.filter_combo.currentIndexChanged.connect(self.refresh_requested)

        toolbar_layout.addWidget(self.add_btn)
        toolbar_layout.addWidget(self.edit_btn)
        toolbar_layout.addWidget(self.archive_btn)
        toolbar_layout.addWidget(self.delete_btn)
        toolbar_layout.addStretch()
        toolbar_layout.addWidget(QLabel("Фильтр:"))
        toolbar_layout.addWidget(self.filter_combo)
        toolbar_layout.addWidget(self.refresh_btn)

        layout.addLayout(toolbar_layout)

        # Tree
        self.active_tree = self._create_tree()
        layout.addWidget(self.active_tree)

        self.active_tab.setLayout(layout)

    def build_archive_tab(self):
        layout = QVBoxLayout()

        toolbar_layout = QHBoxLayout()

        self.restore_btn = QPushButton("Восстановить")
        self.restore_btn.clicked.connect(self.restore_case)

        self.archive_delete_btn = QPushButton("Удалить навсегда")
        self.archive_delete_btn.clicked.connect(self.delete_case)

        toolbar_layout.addWidget(self.restore_btn)
        toolbar_layout.addWidget(self.archive_delete_btn)
        toolbar_layout.addStretch()

        layout.addLayout(toolbar_layout)

        self.archive_tree = self._create_tree()
        layout.addWidget(self.archive_tree)

        self.archive_tab.setLayout(layout)

    def get_selected_case(self):
        current_tree = self.active_tree if self.tabs.currentIndex() == 0 else self.archive_tree
        selected = current_tree.selectedItems()
        if not selected:
            return None
        return selected[0].data(0, Qt.ItemDataRole.UserRole)

    def add_case(self):
        cases = [c for c in db.get_all_cases() if not c['is_archived']]
        dialog = AddCaseDialog(self, all_cases=cases)
        if dialog.exec():
            title, comment, url, parent_id, link_type = dialog.get_data()
            if not title or not url:
                QMessageBox.warning(self, "Ошибка", "Название и ссылка обязательны!")
                return
            db.add_case(title, comment, url, parent_id, link_type)
            self.refresh_requested()

    def edit_case(self):
        case = self.get_selected_case()
        if not case:
            QMessageBox.information(self, "Внимание", "Выберите дело для редактирования")
            return

        cases = [c for c in db.get_all_cases() if not c['is_archived']]
        dialog = AddCaseDialog(self, case['id'], case['title'], case['comment'], case['url'], case['parent_id'], case['link_type'], cases)
        if dialog.exec():
            title, comment, url, parent_id, link_type = dialog.get_data()
            if not title or not url:
                QMessageBox.warning(self, "Ошибка", "Название и ссылка обязательны!")
                return
            db.update_case_details(case['id'], title, comment, url, parent_id, link_type)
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

    def archive_case(self):
        case = self.get_selected_case()
        if not case:
            QMessageBox.information(self, "Внимание", "Выберите дело для архивации")
            return

        db.set_case_archived(case['id'], True)
        self.refresh_requested()

    def restore_case(self):
        case = self.get_selected_case()
        if not case:
            QMessageBox.information(self, "Внимание", "Выберите дело для восстановления")
            return

        db.set_case_archived(case['id'], False)
        self.refresh_requested()

    def refresh_requested(self):
        cases = db.get_all_cases()
        self.active_tree.clear()
        self.archive_tree.clear()

        filter_type = self.filter_combo.currentText()
        today = datetime.now().date()

        # Separate cases into active and archived
        active_cases = [c for c in cases if not c['is_archived']]
        archived_cases = [c for c in cases if c['is_archived']]

        def _populate_tree(tree, case_list, apply_filter=False):
            # Create a dictionary of case_id -> case_dict
            case_map = {c['id']: c for c in case_list}
            items = {}

            # First pass: create all items
            for c in case_list:
                item = QTreeWidgetItem()
                item.setText(0, str(c['id']))

                title = c['title']
                if c.get('link_type') and c['link_type'] != "Нет":
                    title += f" ({c['link_type']})"

                item.setText(1, title)
                item.setText(2, c['comment'] or "")
                item.setText(3, c['last_status'] or "")
                item.setText(4, c['last_date'] or "")
                item.setText(5, c['last_checked'] or "")
                item.setData(0, Qt.ItemDataRole.UserRole, c)
                items[c['id']] = item

            # Second pass: establish hierarchy and filtering
            for c in case_list:
                item = items[c['id']]
                parent_id = c.get('parent_id')

                # Filtering logic for active tab
                show_item = True
                if apply_filter and filter_type != "Все" and c['last_date']:
                    try:
                        # expected format: DD.MM.YYYY HH:MM or DD.MM.YYYY
                        date_str = c['last_date'].split(' ')[0]
                        case_date = datetime.strptime(date_str, "%d.%m.%Y").date()

                        if filter_type == "Предстоящие":
                            show_item = case_date >= today
                        elif filter_type == "Прошедшие":
                            show_item = case_date < today
                    except ValueError:
                        # If date can't be parsed, show it in 'Все' only or decide otherwise. Let's show it always if we can't parse it.
                        show_item = (filter_type == "Все")

                if parent_id and parent_id in items:
                    # Attach to parent if it's in the current view
                    items[parent_id].addChild(item)
                    # If child matches filter but parent doesn't, we should make sure parent is visible?
                    # For simplicity, if parent is hidden by filter, child is hidden.
                elif show_item:
                    # Add as top-level item only if it's a root item AND it passes the filter
                    tree.addTopLevelItem(item)

            tree.expandAll()

        # We populate the active tree with filtering
        _populate_tree(self.active_tree, active_cases, apply_filter=True)

        # We populate the archive tree without date filtering
        _populate_tree(self.archive_tree, archived_cases, apply_filter=False)
