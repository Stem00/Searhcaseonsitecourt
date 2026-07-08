import sys
import threading
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QTimer
import ui
import tracker
import db

from PyQt6.QtCore import pyqtSignal, QObject

class SignalHub(QObject):
    refresh_ui = pyqtSignal()
    status_msg = pyqtSignal(str)

class MainApp:
    def __init__(self):
        self.hub = SignalHub()
        self.hub.refresh_ui.connect(self._do_refresh_ui)
        self.hub.status_msg.connect(self._do_status_msg)

        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False) # Keep running in tray

        # Init DB
        db.init_db()

        # Main Window
        self.window = ui.MainWindow()
        self.window.check_requested.connect(self.run_manual_check)
        self.window.refresh_requested()

        # Setup System Tray
        self.setup_tray()

        # Background Timer (1.5 hours = 5400000 ms)
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self.run_background_check)
        self.check_timer.start(5400000)

        # Override close event
        self.window.closeEvent = self.close_event

        self.window.show()

    def setup_tray(self):
        self.tray = QSystemTrayIcon()

        # Fallback icon if no custom one
        icon = self.window.style().standardIcon(self.window.style().StandardPixmap.SP_ComputerIcon)
        self.tray.setIcon(icon)
        self.tray.setVisible(True)

        # Tray Menu
        self.menu = QMenu()

        restore_action = QAction("Открыть", self.menu)
        restore_action.triggered.connect(self.window.showNormal)
        self.menu.addAction(restore_action)

        check_action = QAction("Проверить сейчас", self.menu)
        check_action.triggered.connect(self.run_manual_check)
        self.menu.addAction(check_action)

        quit_action = QAction("Выход", self.menu)
        quit_action.triggered.connect(self.quit_app)
        self.menu.addAction(quit_action)

        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.tray_activated)

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.window.showNormal()

    def close_event(self, event):
        event.ignore()
        self.window.hide()
        self.tray.showMessage(
            "Судебный трекер",
            "Приложение свернуто в трей и продолжает работу.",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )

    def run_background_check(self):
        # Run check in a separate thread so it doesn't freeze the GUI
        thread = threading.Thread(target=self._perform_check)
        thread.start()

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.window.refresh_requested()
            self.window.showNormal()

    def run_manual_check(self):
        self.window.statusBar().showMessage("Проверка данных...")
        self.run_background_check()

    def _perform_check(self):
        tracker.check_all_cases()
        # Signal the main thread to update UI
        self.hub.refresh_ui.emit()
        self.hub.status_msg.emit("Проверка завершена")

    def _do_refresh_ui(self):
        self.window.refresh_requested()

    def _do_status_msg(self, msg):
        self.window.statusBar().showMessage(msg, 3000)

    def quit_app(self):
        self.tray.hide()
        self.app.quit()
        sys.exit()

if __name__ == "__main__":
    app = MainApp()
    sys.exit(app.app.exec())
