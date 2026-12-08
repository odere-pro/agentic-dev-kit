"""Rules per regulation, one module per document. IDs are stable; skills cite them."""

from __future__ import annotations

from devkit_regcheck.core import Rule
from devkit_regcheck.rules import (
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

REGISTRY: dict[str, list[Rule]] = {
    "gdpr": gdpr.RULES,
    "pdl": pdl.RULES,
    "mdr": mdr.RULES,
    "ai-act": ai_act.RULES,
    "ehds": ehds.RULES,
    "nis2": nis2.RULES,
    "hslf-fs": hslf_fs.RULES,
    "osl": osl.RULES,
    "iec-62304": iec_62304.RULES,
    "iso-14971": iso_14971.RULES,
    "iec-62366": iec_62366.RULES,
    "owasp-llm": owasp_llm.RULES,
}
