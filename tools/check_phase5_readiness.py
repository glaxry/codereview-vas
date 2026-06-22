"""Static safety and linkage validation for Phase 5 readiness assets."""

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import cast

import yaml
from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from codereview_mas_observability import MetricRegistry
from codereview_mas_operations import FaultScenario
from pydantic import Field

ROOT = Path(__file__).resolve().parents[1]


class AlertSpec(StrictModel):
    id: ShortText
    metric: ShortText
    severity: str = Field(pattern=r"^(warning|critical)$")
    owner: ShortText
    comparator: str = Field(pattern=r"^(lt|gt)$")
    threshold: float
    window: ShortText
    suppression: ShortText
    runbook: ShortText
    drill_case: FaultScenario


class AlertConfig(StrictModel):
    version: SemVer
    alerts: tuple[AlertSpec, ...] = Field(min_length=10)


class SloSpec(StrictModel):
    id: ShortText
    metric: ShortText
    objective: float | None = Field(default=None, ge=0.0, le=1.0)
    percentile: int | None = Field(default=None, ge=1, le=100)
    threshold: float | None = Field(default=None, ge=0)
    window: ShortText
    owner: ShortText


class SloConfig(StrictModel):
    version: SemVer
    slos: tuple[SloSpec, ...] = Field(min_length=4)


class DrillSpec(StrictModel):
    scenario: FaultScenario
    expected: ShortText
    owner: ShortText


class DrillConfig(StrictModel):
    version: SemVer
    environment: ShortText
    external_side_effects: bool
    drills: tuple[DrillSpec, ...] = Field(min_length=6)


def _load_yaml(path: Path) -> object:
    return cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))


def _mapping(value: object, label: str) -> Mapping[str, object]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise ValueError(f"{label} must be a string-keyed mapping")
    return cast(Mapping[str, object], value)


def check() -> tuple[str, ...]:
    alerts = AlertConfig.model_validate(
        _load_yaml(ROOT / "deploy" / "observability" / "alerts.yaml")
    )
    slos = SloConfig.model_validate(_load_yaml(ROOT / "deploy" / "observability" / "slos.yaml"))
    drills = DrillConfig.model_validate(_load_yaml(ROOT / "deploy" / "operations" / "drills.yaml"))
    if drills.external_side_effects:
        raise ValueError("readiness drills must not enable external side effects")
    if {item.scenario for item in drills.drills} != set(FaultScenario):
        raise ValueError("every required fault scenario must have a drill")
    registered_metrics = MetricRegistry._allowed_names
    for alert in alerts.alerts:
        if alert.metric not in registered_metrics:
            raise ValueError(f"alert metric is not registered: {alert.metric}")
        if not (ROOT / alert.runbook).is_file():
            raise ValueError(f"alert runbook is missing: {alert.runbook}")
    for slo in slos.slos:
        if slo.metric not in registered_metrics:
            raise ValueError(f"SLO metric is not registered: {slo.metric}")
    collector = _mapping(
        _load_yaml(ROOT / "deploy" / "observability" / "collector.yaml"), "collector"
    )
    processor_text = json.dumps(collector.get("processors"), sort_keys=True)
    for required in ("tail_sampling", "attributes/redact", "retain-errors", "retain-security"):
        if required not in processor_text:
            raise ValueError(f"collector control is missing: {required}")
    dashboard = _mapping(
        cast(
            object,
            json.loads(
                (ROOT / "deploy" / "observability" / "dashboard.json").read_text(encoding="utf-8")
            ),
        ),
        "dashboard",
    )
    panels = dashboard.get("panels")
    if not isinstance(panels, list) or len(panels) < 10:
        raise ValueError("dashboard must cover all ten readiness metrics")
    secret_literal = re.compile(
        r"(?:sk-[A-Za-z0-9_-]{12,}|AKIA[0-9A-Z]{16}|-----BEGIN .*PRIVATE KEY-----)"
    )
    for relative in (
        Path("deploy/mvp/config.example.yaml"),
        Path("deploy/production/config.example.yaml"),
    ):
        text = (ROOT / relative).read_text(encoding="utf-8")
        config = _mapping(cast(object, yaml.safe_load(text)), str(relative))
        if config.get("deployment_enabled") is not False:
            raise ValueError(f"deployment template must remain disabled: {relative}")
        if secret_literal.search(text):
            raise ValueError(f"deployment template contains a literal secret: {relative}")
    return (
        f"alerts={len(alerts.alerts)}",
        f"slos={len(slos.slos)}",
        f"drills={len(drills.drills)}",
        f"dashboard_panels={len(panels)}",
        "external_side_effects=false",
    )


def main() -> int:
    for result in check():
        print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
