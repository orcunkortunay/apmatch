import pytest
import yaml

from apmatch.cli import main
from apmatch.config import ConfigError, load_profile
from apmatch.connectors import DataError, connect
from apmatch.pipeline import Pipeline
from conftest import COMPANIES


def change(folder, edit):
    path = folder / "company.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    edit(data)
    path.write_text(yaml.safe_dump(data), encoding="utf-8")


@pytest.mark.parametrize(
    ("edit", "message"),
    [
        (lambda d: d["tolerances"].update(price_percent=2), "tolerances.price_percent"),
        (lambda d: d["checks"].update({"line.prise": {}}), "line.prise"),
        (lambda d: d["checks"].update({"line.price": {"policy": "purchasing.md#Nope"}}), "Nope"),
        (lambda d: d["approval"].update(levels=[{"up_to": 100, "role": "a"}]), "up_to: null"),
        (lambda d: d["approval"].update(override_role="nobody"), "override_role"),
        (lambda d: d.update(tolerance_overrides=[{"categories": ["x"], "set": {"prise": 1}}]), "prise"),
        (lambda d: d.update(custom_rules=[{"id": "x", "message": "m", "when": [{"field": "vendor.nam", "op": "==", "value": 1}]}]), "vendor.nam"),
        (lambda d: d["company"].update(id="other"), "must equal folder"),
    ],
)  # fmt: skip
def test_mistakes_in_settings_are_reported(company_copy, edit, message):
    folder = company_copy("nordwerk")
    change(folder, edit)
    with pytest.raises(ConfigError, match=message.replace(".", r"\.")):
        Pipeline(load_profile(folder))


def test_missing_column_names_the_file_and_column(company_copy):
    folder = company_copy("nordwerk")
    change(folder, lambda d: d["data"]["tables"]["vendors"]["columns"].update(name="NAME9"))
    with pytest.raises(DataError, match="NAME9"):
        connect(load_profile(folder)).vendors()


def test_sql_connector_cannot_write(company_copy):
    folder = company_copy("harborline")
    change(folder, lambda d: d["data"]["tables"]["vendors"].update(source="DELETE FROM supplier"))
    with pytest.raises((DataError, ConfigError)):
        connect(load_profile(folder)).vendors()


def test_new_company_from_template_works_at_once(tmp_path, capsys):
    import shutil

    shutil.copytree(COMPANIES / "_template", tmp_path / "_template")
    assert main(["--companies", str(tmp_path), "new", "acme"]) == 0
    assert main(["--companies", str(tmp_path), "validate"]) == 0
    assert "acme: ok. 1 vendors, 1 open orders" in capsys.readouterr().out
    assert main(["--companies", str(tmp_path), "new", "acme"]) == 2
    assert main(["--companies", str(tmp_path), "new", "../evil"]) == 2


def test_every_finding_can_cite_a_policy(pipeline):
    for company in ("nordwerk", "brightdesk", "harborline"):
        p = pipeline(company)
        assert not [c for c, s in p.catalogue.items() if s.policy_query and not p.policies.search(s.policy_query, 1)]
