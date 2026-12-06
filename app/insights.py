"""Waste detection rules.

These are pure functions: they take rows in and return findings out, with no
database access. That makes them easy to test and reuse (the n8n weekly report
will call the same code).
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

SPIKE_FACTOR = Decimal("2")            # a day must cost more than 2x the usual
MIN_SPIKE_DELTA = Decimal("1.00")      # ...and at least $1 more, to ignore noise
MIN_HISTORY_DAYS = 7                   # need a week of data to know what "usual" is
CONCENTRATION_THRESHOLD = Decimal("0.40")
CENTS = Decimal("0.01")

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


@dataclass(frozen=True)
class Row:
    usage_date: date
    service: str
    resource_id: str
    project_tag: str | None
    cost: Decimal


def _money(value: Decimal) -> Decimal:
    return value.quantize(CENTS)


def _group_consecutive(days: list[date]) -> list[list[date]]:
    """[Nov 3, Nov 4, Nov 8] -> [[Nov 3, Nov 4], [Nov 8]]"""
    groups: list[list[date]] = []
    for day in days:
        if groups and day - groups[-1][-1] == timedelta(days=1):
            groups[-1].append(day)
        else:
            groups.append([day])
    return groups


def find_cost_spikes(rows: list[Row]) -> list[dict]:
    daily: dict[str, dict[date, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    service_of: dict[str, str] = {}
    for r in rows:
        daily[r.resource_id][r.usage_date] += r.cost
        service_of[r.resource_id] = r.service

    findings = []
    for resource, by_day in daily.items():
        if len(by_day) < MIN_HISTORY_DAYS:
            continue
        # The median is the "usual" daily cost. Unlike the average, a few
        # spike days barely move it.
        baseline = median(by_day.values())
        if baseline <= 0:
            continue

        spike_days = sorted(
            day
            for day, cost in by_day.items()
            if cost > baseline * SPIKE_FACTOR and cost - baseline >= MIN_SPIKE_DELTA
        )
        for group in _group_consecutive(spike_days):
            excess = sum((by_day[d] - baseline for d in group), Decimal(0))
            when = (
                group[0].isoformat()
                if len(group) == 1
                else f"{group[0].isoformat()} to {group[-1].isoformat()}"
            )
            findings.append(
                {
                    "type": "cost_spike",
                    "severity": "high",
                    "resource_id": resource,
                    "service": service_of[resource],
                    "message": (
                        f"Cost spike on {resource} ({service_of[resource]}) on {when}: "
                        f"${_money(excess)} above its usual ${_money(baseline)}/day"
                    ),
                    "cost_impact": _money(excess),
                }
            )
    return findings


def find_untagged(rows: list[Row]) -> list[dict]:
    totals: dict[str, Decimal] = defaultdict(Decimal)
    service_of: dict[str, str] = {}
    for r in rows:
        if r.project_tag is None:
            totals[r.resource_id] += r.cost
            service_of[r.resource_id] = r.service

    return [
        {
            "type": "untagged_resource",
            "severity": "medium",
            "resource_id": resource,
            "service": service_of[resource],
            "message": (
                f"{resource} ({service_of[resource]}) has no project tag; "
                f"${_money(total)} of spend cannot be attributed to a project"
            ),
            "cost_impact": _money(total),
        }
        for resource, total in sorted(totals.items(), key=lambda x: x[1], reverse=True)
    ]


def find_concentration(rows: list[Row]) -> list[dict]:
    total = sum((r.cost for r in rows), Decimal(0))
    if total <= 0:
        return []

    by_service: dict[str, Decimal] = defaultdict(Decimal)
    for r in rows:
        by_service[r.service] += r.cost

    findings = []
    for service, cost in by_service.items():
        share = cost / total
        if share > CONCENTRATION_THRESHOLD:
            findings.append(
                {
                    "type": "service_concentration",
                    "severity": "low",
                    "resource_id": None,
                    "service": service,
                    "message": f"{service} accounts for {share * 100:.0f}% of total spend",
                    "cost_impact": _money(cost),
                }
            )
    return findings


def detect_waste(rows: list[Row]) -> list[dict]:
    findings = find_cost_spikes(rows) + find_untagged(rows) + find_concentration(rows)
    # Most severe first; within a severity, biggest dollar impact first
    findings.sort(key=lambda f: (SEVERITY_ORDER[f["severity"]], -f["cost_impact"]))
    return findings