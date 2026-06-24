import json
import os

BASE_DIR = os.path.dirname(__file__)
CONFIG_DIR = os.path.join(BASE_DIR, "Configs")

ENV = os.environ.get("ORCH_ENV", "test")  # default to test


def load_config(env: str = ENV) -> dict:
    config_file = os.path.join(CONFIG_DIR, f"config_{env}.json")
    with open(config_file, "r") as f:
        return json.load(f)


CONFIG = load_config()
