from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "shoe_shop.db"
IMPORT_DIR = BASE_DIR / "import"
ASSETS_DIR = BASE_DIR / "assets"
IMAGE_DIR = ASSETS_DIR / "images"

APP_TITLE = "ООО «МирИгрушек»"
