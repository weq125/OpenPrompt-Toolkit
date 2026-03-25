from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
TEMPLATES_DIR = BASE_DIR / "templates"
RESULTS_DIR = BASE_DIR / "results"
REPORTS_DIR = BASE_DIR / "reports"
DEFAULT_TEMPLATE_FILE = TEMPLATES_DIR / "default_templates.json"


def ensure_project_dirs() -> None:
    """确保项目运行所需目录存在。"""
    for directory in [RAW_DATA_DIR, PROCESSED_DATA_DIR, TEMPLATES_DIR, RESULTS_DIR, REPORTS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)

