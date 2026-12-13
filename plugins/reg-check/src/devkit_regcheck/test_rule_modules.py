from __future__ import annotations

from types import ModuleType

import pytest

from devkit_regcheck.rules import (
    REGISTRY,
    ai_act,
    ehds,
    gdpr,
    hslf_fs,
    iec_62304,
    iec_62366,
    iso_14971,
    mdr,
    nis2,
    osl,
    owasp_llm,
    pdl,
)

pytestmark = pytest.mark.req("SO-07")

MODULES: dict[str, ModuleType] = {
    "ai-act": ai_act,
    "ehds": ehds,
    "gdpr": gdpr,
    "hslf-fs": hslf_fs,
    "iec-62304": iec_62304,
    "iec-62366": iec_62366,
    "iso-14971": iso_14971,
    "mdr": mdr,
    "nis2": nis2,
    "osl": osl,
    "owasp-llm": owasp_llm,
    "pdl": pdl,
}


@pytest.mark.parametrize(("key", "module"), sorted(MODULES.items()))
def test_each_rule_module_is_the_registry_entry_with_unique_ids_of_one_prefix(key: str, module: ModuleType) -> None:
    rules = module.RULES
    ids = [r.id for r in rules]
    prefix = ids[0].rsplit("-", 1)[0]
    assert REGISTRY[key] is rules
    assert len(set(ids)) == len(ids) and all(i.rsplit("-", 1)[0] == prefix for i in ids)


@pytest.mark.parametrize(("key", "module"), sorted(MODULES.items()))
def test_each_rule_is_a_code_check_or_a_question_for_a_person(key: str, module: ModuleType) -> None:
    for rule in module.RULES:
        assert rule.title and rule.source, rule.id
        assert (rule.check is not None) or rule.question, rule.id
        if rule.check is not None:
            assert rule.why and rule.fix, rule.id


def test_the_registry_has_each_module_once() -> None:
    assert set(REGISTRY) == set(MODULES)
