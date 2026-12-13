from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import devkit_config
from devkit_config.yaml_subset import dump as dump_yaml
from devkit_regcheck.config import Config
from devkit_regcheck.core import declared_ids, load_declared
from devkit_regcheck.profile import UNKNOWN, Profile, ProfileError, check_evidence, load_profile

ART_LABEL = "gdpr Art 28, 44"
APPLIES, LIMITED, NOT_NOW, LATER = "applies", "limited", "not now", "if scope changes"
Values = dict[str, object]
Decision = tuple[str, str]


@dataclass(frozen=True)
class Route:
    doc: str
    label: str
    mark: str
    reason: str


@dataclass(frozen=True)
class Row:
    doc: str
    label: str
    reads: tuple[str, ...]
    decide: Callable[[Values], Decision]
    then: tuple[str, ...] = ()
    domain: str = ""


def _gdpr(v: Values) -> Decision:
    if v["personal_data"] is True or v["health_data"] is True:
        return APPLIES, "the app handles personal or health data"
    return NOT_NOW, "no personal or health data"


def _articles(v: Values) -> Decision:
    route = v["model_route"]
    if route == "none":
        return NOT_NOW, "no model call leaves the app"
    if route == "local_only":
        return LIMITED, "the model runs locally; no processor or transfer to a third country"
    return APPLIES, "a cloud model sees the data: processor contract and transfer rules"


def _swedish_health(v: Values) -> Decision:
    if v["sweden"] is False:
        return LATER, "not used in Sweden"
    if v["health_data"] is False:
        return NOT_NOW, "no health data"
    return APPLIES, "Swedish patient data"


def _osl(v: Values) -> Decision:
    base, reason = _swedish_health(v)
    if base == APPLIES and v["inside_ehr"] is False:
        return LIMITED, "Swedish patient data, outside the record system"
    return base, reason


def _scope(reason: str) -> Callable[[Values], Decision]:
    def decide(v: Values) -> Decision:
        if v["medical_purpose"] is False:
            return LATER, "no medical purpose; stays in scope-guard mode"
        return APPLIES, reason

    return decide


def _risk(v: Values) -> Decision:
    if v["medical_purpose"] is False:
        return LIMITED, "no medical purpose; a hazard list is still good practice"
    return APPLIES, "medical purpose: risk management file"


def _model(reason: str) -> Callable[[Values], Decision]:
    def decide(v: Values) -> Decision:
        if v["uses_model"] is False:
            return NOT_NOW, "no model in use"
        return APPLIES, reason

    return decide


def _ehds(v: Values) -> Decision:
    if v["inside_ehr"] is False:
        return NOT_NOW, "outside an EHR"
    if v["medical_purpose"] is True:
        return APPLIES, "the app is an EHR system or part of one"
    if v["medical_purpose"] is False:
        return LIMITED, "a feature inside an EHR is not the EHR system"
    return APPLIES, "unknown: medical_purpose"


def _nis2(v: Values) -> Decision:
    if v["essential_supplier"] is False:
        return NOT_NOW, "not a supplier of an essential service"
    if v["incident_signal"] is True:
        return APPLIES, "supplier of an essential service with an early incident signal"
    if v["incident_signal"] is False:
        return LIMITED, "supplier of an essential service; no early incident signal"
    return APPLIES, "unknown: incident_signal"


def _usability(v: Values) -> Decision:
    if v["user_type"] == "clinician":
        return APPLIES, "clinician user: automation bias is a use error"
    return _scope("medical purpose: usability file")(v)


MEDICAL = "medical"

TABLE: tuple[Row, ...] = (
    Row("gdpr", "gdpr", ("personal_data", "health_data"), _gdpr),
    Row("gdpr", ART_LABEL, ("model_route",), _articles),
    Row("pdl", "pdl", ("sweden", "health_data"), _swedish_health, domain=MEDICAL),
    Row("mdr", "mdr", ("medical_purpose",), _scope("medical purpose: device rules"), domain=MEDICAL),
    Row("ai-act", "ai-act", ("uses_model",), _model("a model output reaches people")),
    Row("ehds", "ehds", ("inside_ehr",), _ehds, ("medical_purpose",), domain=MEDICAL),
    Row("nis2", "nis2", ("essential_supplier",), _nis2, ("incident_signal",)),
    Row("hslf-fs", "hslf-fs", ("sweden", "health_data"), _swedish_health, domain=MEDICAL),
    Row("osl", "osl", ("sweden", "health_data", "inside_ehr"), _osl, domain=MEDICAL),
    Row("iec-62304", "iec-62304", ("medical_purpose",), _scope("medical purpose: software life cycle"), domain=MEDICAL),
    Row("iso-14971", "iso-14971", ("medical_purpose",), _risk, domain=MEDICAL),
    Row("iec-62366", "iec-62366", ("medical_purpose",), _usability, ("user_type",), domain=MEDICAL),
    Row("owasp-llm", "owasp-llm", ("uses_model",), _model("a model reads untrusted text")),
)


def _decide(row: Row, values: Values) -> Decision:
    if row.domain and values["domain"] != row.domain:
        return LATER, f"domain is {values['domain']}, not {row.domain}"
    unknown = [f for f in row.reads if values[f] == UNKNOWN]
    if unknown:
        return APPLIES, f"unknown: {', '.join(unknown)}"
    return row.decide(values)


def route_profile(profile: Profile) -> list[Route]:
    values = profile.resolved()
    routes = []
    for row in TABLE:
        mark, reason = _decide(row, values)
        routes.append(Route(row.doc, row.label, mark, reason))
    return routes


def missing_documents(routes: list[Route], declared: list[str]) -> list[str]:
    wanted = [r.doc for r in routes if r.mark == APPLIES]
    return sorted(dict.fromkeys(d for d in wanted if d not in declared))


def propose(routes: list[Route], declared: dict[str, object] | None) -> dict[str, object]:
    old = declared.get("regulations", []) if declared else []
    kept = [dict(r) for r in old if isinstance(r, dict)] if isinstance(old, list) else []
    known = {str(r.get("id")) for r in kept}
    for r in routes:
        if r.label != r.doc or r.mark not in (APPLIES, LIMITED) or r.doc in known:
            continue
        level = "direct" if r.mark == APPLIES else "indirect"
        kept.append({"id": r.doc, "level": level, "why": r.reason, "met_by": []})
    return {"regulations": kept}


def format_table(routes: list[Route]) -> str:
    width = max(len(r.label) for r in routes)
    rows = [f"{r.label:{width}}  {r.mark:16}  {r.reason}" for r in routes]
    return "\n".join([f"{'document':{width}}  {'mark':16}  reason", *rows])


def _load(cfg: Config, app: str, given: Path | None) -> tuple[Profile, str]:
    if given is not None:
        return load_profile(given), ""
    path = cfg.path("profile", app)
    if path is not None and path.is_file():
        return load_profile(path), ""
    return Profile(), "no profile file; every field is unknown"


@dataclass(frozen=True)
class Routed:
    routes: list[Route]
    declared: dict[str, object] | None
    missing: list[str]
    notes: list[str]
    evidence_notes: list[str]


def route_app(cfg: Config, app: str, given: Path | None = None) -> Routed:
    profile, note = _load(cfg, app, given)
    checked, evidence_notes = check_evidence(profile, cfg.root)
    routes = route_profile(checked)
    declared = load_declared(cfg, app)
    missing = missing_documents(routes, declared_ids(declared))
    return Routed(routes, declared, missing, [note] if note else [], evidence_notes)


def route_main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        prog="devkit_regcheck route",
        description="The router: one decision table from profile fields to a mark per document.",
    )
    ap.add_argument("--app", required=True)
    ap.add_argument("--profile", type=Path, default=None)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    known = devkit_config.apps(root)
    if args.app not in known:
        print(f"route: unknown app {args.app}; [project] apps lists: {', '.join(known) or 'none'}")
        return 2
    try:
        routed = route_app(Config.for_root(root), args.app, args.profile)
    except ProfileError as err:
        print(f"route: {err}")
        return 2
    print(f"== {args.app}" + (f" ({routed.notes[0]})" if routed.notes else ""))
    print("\n".join(routed.evidence_notes), end="\n" if routed.evidence_notes else "")
    print(format_table(routed.routes))
    print(f"missing: {', '.join(routed.missing) or 'none'}")
    print("proposed regulations.yaml")
    print(dump_yaml(propose(routed.routes, routed.declared)).rstrip())
    return 1 if routed.missing else 0
