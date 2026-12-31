import json
import re
from pathlib import Path

import pytest

from dbdocs.core.config import DbDocsConfig
from dbdocs.site import llms_txt
from dbdocs.site.builder import ReportBuilder

FIXTURE = Path(__file__).parents[2] / "fixtures" / "jaffle_shop"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "out"
    config = DbDocsConfig(
        target_dir=str(FIXTURE), project_name="jaffle_shop", site_description="Coffee."
    )
    ReportBuilder(config).generate(output_dir=str(out))
    return out


def test_every_link_is_a_file_of_the_site(site):
    links = re.findall(r"\]\(([^)]+)\)", (site / "llms.txt").read_text(encoding="utf-8"))
    assert "api/v1/index.json" in links
    assert all((site / link).is_file() for link in links)


def test_every_field_it_names_exists_in_a_node_file(site):
    guide = (site / "llms.txt").read_text(encoding="utf-8")
    node = json.loads((site / "api/v1/nodes/model.jaffle_shop.orders.json").read_text("utf-8"))
    assert llms_txt.NODE_FIELDS
    assert all(f"`{field}`" in guide and field in node for field in llms_txt.NODE_FIELDS)


def test_it_has_no_headings_before_the_file_lists(site):
    lines = (site / "llms.txt").read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if line.startswith("#")] == ["# jaffle_shop", "## API"]


def test_it_says_what_column_lineage_leaves_out(site):
    guide = (site / "llms.txt").read_text(encoding="utf-8")
    skipped = json.loads((site / "api/v1/column-lineage.json").read_text("utf-8"))["skipped"]
    assert skipped == 0
    assert "`skipped` in `api/v1/column-lineage.json`" in guide


def test_title_and_summary_come_from_the_project(site):
    lines = (site / "llms.txt").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# jaffle_shop"
    assert lines[2].startswith("> ") and lines[2].endswith(" Coffee.")


def test_a_multiline_description_stays_in_the_summary():
    lines = llms_txt.render(
        {"project_name": "p", "site_description": "One.\n\n## Two", "generated_at": "now"}
    ).splitlines()
    assert lines[0] == "# p"
    assert lines[2].endswith("Built now. One. ## Two")
