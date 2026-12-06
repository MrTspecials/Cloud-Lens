from datetime import date, timedelta
from decimal import Decimal

from app.insights import (
    Row,
    detect_waste,
    find_concentration,
    find_cost_spikes,
    find_untagged,
)

START = date(2026, 11, 1)


def rows_for(resource, costs, service="Amazon EC2", tag="web-app"):
    return [
        Row(START + timedelta(days=i), service, resource, tag, Decimal(str(c)))
        for i, c in enumerate(costs)
    ]


# ---- spike rule -----------------------------------------------------------

def test_spike_detected_and_grouped():
    findings = find_cost_spikes(rows_for("i-001", [5] * 8 + [30, 30]))
    assert len(findings) == 1  # two consecutive days = one finding
    f = findings[0]
    assert f["type"] == "cost_spike"
    assert f["severity"] == "high"
    assert f["resource_id"] == "i-001"
    assert f["cost_impact"] == Decimal("50.00")


def test_steady_cost_has_no_spike():
    assert find_cost_spikes(rows_for("i-001", [5] * 10)) == []


def test_short_history_is_skipped():
    assert find_cost_spikes(rows_for("i-001", [5, 5, 50])) == []


def test_tiny_absolute_change_is_ignored():
    # 3x the usual, but only $0.20 more, so it is noise
    assert find_cost_spikes(rows_for("i-001", [0.10] * 9 + [0.30])) == []


def test_separate_spikes_are_separate_findings():
    findings = find_cost_spikes(rows_for("i-001", [5, 5, 5, 30, 5, 5, 5, 30, 5, 5]))
    assert len(findings) == 2


# ---- untagged rule --------------------------------------------------------

def test_untagged_resource_flagged():
    rows = rows_for("i-1", [2, 2, 2], tag=None) + rows_for("i-2", [1, 1, 1])
    findings = find_untagged(rows)
    assert len(findings) == 1
    assert findings[0]["resource_id"] == "i-1"
    assert findings[0]["cost_impact"] == Decimal("6.00")


def test_tagged_resources_not_flagged():
    assert find_untagged(rows_for("i-2", [1, 1, 1], tag="web-app")) == []


# ---- concentration rule ---------------------------------------------------

def test_dominant_service_flagged():
    rows = (
        rows_for("a", [80], service="Amazon EC2")
        + rows_for("b", [10], service="Amazon S3")
        + rows_for("c", [10], service="AWS Lambda")
    )
    findings = find_concentration(rows)
    assert len(findings) == 1
    assert findings[0]["service"] == "Amazon EC2"
    assert "80%" in findings[0]["message"]


def test_balanced_services_not_flagged():
    rows = (
        rows_for("a", [10], service="Amazon EC2")
        + rows_for("b", [10], service="Amazon S3")
        + rows_for("c", [10], service="AWS Lambda")
    )
    assert find_concentration(rows) == []


# ---- combined -------------------------------------------------------------

def test_findings_sorted_by_severity():
    rows = rows_for("i-001", [5] * 8 + [30, 30]) + rows_for(
        "bucket", [1] * 10, service="Amazon S3", tag=None
    )
    severities = [f["severity"] for f in detect_waste(rows)]
    assert severities == ["high", "medium", "low"]


def test_no_rows_no_findings():
    assert detect_waste([]) == []


# ---- the endpoint ---------------------------------------------------------

def build_csv():
    lines = ["date,service,region,resource_id,cost_usd,project_tag"]
    for n in range(10):
        day = START + timedelta(days=n)
        ec2 = "40.00" if n == 9 else "5.00"
        lines.append(f"{day},Amazon EC2,ap-south-1,i-001,{ec2},web-app")
        lines.append(f"{day},Amazon S3,ap-south-1,bucket-1,1.00,")
    return "\n".join(lines) + "\n"


def upload(client, headers):
    return client.post(
        "/costs/upload",
        headers=headers,
        files={"file": ("costs.csv", build_csv(), "text/csv")},
    )


def test_waste_requires_login(client):
    assert client.get("/insights/waste").status_code == 401


def test_waste_report_after_upload(client, auth_headers):
    upload(client, auth_headers)
    body = client.get("/insights/waste", headers=auth_headers).json()
    assert body["summary"] == {"total": 3, "high": 1, "medium": 1, "low": 1}
    assert [f["type"] for f in body["findings"]] == [
        "cost_spike",
        "untagged_resource",
        "service_concentration",
    ]
    assert body["findings"][0]["resource_id"] == "i-001"
    assert Decimal(body["findings"][0]["cost_impact"]) == Decimal("35.00")


def test_waste_report_empty_for_new_user(client, auth_headers):
    body = client.get("/insights/waste", headers=auth_headers).json()
    assert body["summary"]["total"] == 0
    assert body["findings"] == []


def test_date_filter_removes_spike(client, auth_headers):
    upload(client, auth_headers)
    # the spike is on Nov 10; stopping at Nov 9 leaves only steady days
    body = client.get(
        "/insights/waste?date_to=2026-11-09", headers=auth_headers
    ).json()
    assert "cost_spike" not in [f["type"] for f in body["findings"]]


def test_waste_rejects_reversed_dates(client, auth_headers):
    res = client.get(
        "/insights/waste?date_from=2026-11-05&date_to=2026-11-01",
        headers=auth_headers,
    )
    assert res.status_code == 400