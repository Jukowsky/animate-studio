from animate_studio.article import parse
from animate_studio.plan import rules
from animate_studio.plan.schema import validate
from animate_studio.scene.templates import TEMPLATES, catalog

ARTICLE = """Başlık

Bölüm bir
Hollanda küçük bir ülkeydi. Amsterdam'dan gemiler çıktı. Sermaye 6,4 milyon florin oldu.
Tüccar ile esnaf kavga etti. 1602'de ve 1610'da yasalar çıktı.
"""


def test_rule_plan_covers_every_sentence():
    doc = parse(ARTICLE)
    plan = validate(rules.build_plan(doc), doc, fallback=rules.choose)
    covered = [i for b in plan["beats"] for i in b["sentences"]]
    assert covered == list(range(len(doc["sentences"])))
    assert all(b["template"] in TEMPLATES for b in plan["beats"])


def test_rule_choices():
    assert rules.choose("Sermaye 6,4 milyon florin oldu.")[0] == "number"
    assert rules.choose("Hollanda küçük bir ülkeydi.")[0] == "map"
    assert rules.choose("1602'de ve 1610'da yasalar çıktı.")[0] == "timeline"
    assert rules.choose("Tüccar ile esnaf kavga etti.")[0] == "two_figures"
    template, params = rules.choose("Bugün kiralar 12.000 TL'yi aştı.")
    assert template == "number" and params["value"] == "12.000" and params["unit"] == "TL"


def test_validate_repairs():
    doc = parse(ARTICLE)
    broken = {"beats": [{"sentences": [], "template": "title", "params": {}, "duration": 2},
                        {"sentences": [1, 1, 99], "template": "no_such_template", "params": {}}]}
    plan = validate(broken, doc, fallback=rules.choose)
    assert plan["beats"][0]["template"] == "title"
    assert sorted(i for b in plan["beats"] for i in b["sentences"]) == list(range(len(doc["sentences"])))
    assert [b["id"] for b in plan["beats"]] == list(range(len(plan["beats"])))


def test_catalog_documents_every_template():
    text = catalog()
    for name, f in TEMPLATES.items():
        assert f"### {name}" in text and "params" in (f.__doc__ or "")


def test_rule_values_are_known_names():
    from animate_studio.scene.figures import ROLES
    from animate_studio.scene.icons import ICONS
    assert set(rules.ROLE.values()) <= set(ROLES)
    assert set(rules.ICON.values()) <= set(ICONS)
