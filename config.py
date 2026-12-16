import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESOURCES_DIR = os.path.join(BASE_DIR, "resources")
IMAGES_DIR = os.path.join(RESOURCES_DIR, "images")

LOGO_PATH = os.path.join(RESOURCES_DIR, "logo.png")
APP_ICON_PATH = os.path.join(RESOURCES_DIR, "app_icon.ico")
PLACEHOLDER_PATH = os.path.join(RESOURCES_DIR, "picture.png")

DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "Masha2006"
DB_NAME = "chudo_shoes_db"

COLOR_MAIN_BG = "#FFFFFF"
COLOR_SECONDARY_BG = "#D2F6E7"
COLOR_ACCENT = "#70B2AF"
COLOR_LOW_STOCK = "#FF8080"

FONT_FAMILY = "Calibri"
APP_TITLE = "Оформление заказов обуви — Торговая компания «Чудо Обувь»"