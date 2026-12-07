"""Central paths and settings."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = Path(os.getenv("RAW_CSV", ROOT / "data" / "raw" / "food_delivery.csv"))
CLEAN_CSV = ROOT / "data" / "processed" / "food_delivery_clean.csv"
REPORT_DIR = ROOT / "reports"

try:  # optional .env support
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

MYSQL = {
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "port": os.getenv("MYSQL_PORT", "3306"),
    "database": os.getenv("MYSQL_DB", "merithi_db"),
}


def mysql_url(with_db: bool = True) -> str:
    m = MYSQL
    base = f"mysql+pymysql://{m['user']}:{m['password']}@{m['host']}:{m['port']}"
    return f"{base}/{m['database']}" if with_db else base
