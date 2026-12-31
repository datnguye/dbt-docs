"""What the GitHub Marketplace asks of ``action.yml``."""

from pathlib import Path

import yaml

ACTION = Path(__file__).resolve().parents[2] / "action.yml"


def test_the_action_can_be_listed_on_the_marketplace():
    action = yaml.safe_load(ACTION.read_text(encoding="utf-8"))
    assert action["name"] == "dbdocs for dbt"
    assert len(action["description"]) < 125
    assert action["branding"] == {"icon": "git-merge", "color": "orange"}
