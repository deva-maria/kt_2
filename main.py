import os
import sys

from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import QApplication

import config
from ui.main_window import main_window


def configure_application(app):
    app.setFont(QFont(config.FONT_FAMILY, 10))
    if os.path.exists(config.APP_ICON_PATH):
        app.setWindowIcon(QIcon(config.APP_ICON_PATH))


def main():
    app = QApplication(sys.argv)
    configure_application(app)
    window = main_window()
    window.show()
    exit_code = app.exec()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()