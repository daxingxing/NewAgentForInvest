"""Load strategy/risk parameters from config/settings.yaml (falling back
to config/settings.example.yaml if no local override exists)."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = REPO_ROOT / "config"


def load_config(path: str | None = None) -> dict:
    if path is not None:
        config_path = Path(path)
    else:
        local = CONFIG_DIR / "settings.yaml"
        config_path = local if local.exists() else CONFIG_DIR / "settings.example.yaml"

    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)
