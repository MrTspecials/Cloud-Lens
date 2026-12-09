from decimal import Decimal

CSV = (
    "date,service,region,resource_id,cost_usd,project_tag\n"
    "2026-11-01,Amazon EC2,ap-south-1,i-001,10.50,web-app\n"
    "2026-11-02,Amazon S3,ap-south-1,bucket-1,1.25,\n"
)


def upload(client, headers, content=CSV):
    return client.post(
        "/costs/upload",
        headers=headers,
        files={"file": ("costs.csv", content, "text/csv")},
    )


def test_summary_requires_login(client):
    assert client.get("/costs/summary").status_code == 401


def test_summary_totals_and_services(client, auth_headers):
    upload(client, auth_headers)
    body = client.get("/costs/summary", headers=auth_headers).json()
    assert Decimal(body["total_cost"]) == Decimal("11.75")
    assert body["record_count"] == 2
    services = {s["service"]: Decimal(s["cost"]) for s in body["by_service"]}
    assert services == {"Amazon EC2": Decimal("10.50"), "Amazon S3": Decimal("1.25")}
    assert body["by_service"][0]["service"] == "Amazon EC2"  # highest cost first


def test_summary_by_day_and_untagged(client, auth_headers):
    upload(client, auth_headers)
    body = client.get("/costs/summary", headers=auth_headers).json()
    assert [d["usage_date"] for d in body["by_day"]] == ["2026-11-01", "2026-11-02"]
    projects = {p["project_tag"]: Decimal(p["cost"]) for p in body["by_project"]}
    assert projects == {"web-app": Decimal("10.50"), "untagged": Decimal("1.25")}


def test_summary_date_filter(client, auth_headers):
    upload(client, auth_headers)
    body = client.get(
        "/costs/summary?date_from=2026-11-02", headers=auth_headers
    ).json()
    assert Decimal(body["total_cost"]) == Decimal("1.25")
    assert body["record_count"] == 1


def test_summary_empty_for_new_user(client, auth_headers):
    body = client.get("/costs/summary", headers=auth_headers).json()
    assert Decimal(body["total_cost"]) == 0
    assert body["record_count"] == 0
    assert body["by_service"] == []
    assert body["date_from"] is None


def test_summary_only_counts_own_data(client, auth_headers):
    upload(client, auth_headers)
    other = {"email": "other@example.com", "password": "password123"}
    client.post("/auth/register", json=other)
    token = client.post(
        "/auth/login", data={"username": other["email"], "password": other["password"]}
    ).json()["access_token"]
    other_headers = {"Authorization": f"Bearer {token}"}
    body = client.get("/costs/summary", headers=other_headers).json()
    assert body["record_count"] == 0


def test_summary_rejects_reversed_dates(client, auth_headers):
    res = client.get(
        "/costs/summary?date_from=2026-11-05&date_to=2026-11-01", headers=auth_headers
    )
    assert res.status_code == 400


def test_dashboard_page_is_served(client):
    res = client.get("/dashboard")
    assert res.status_code == 200
    assert "CloudLens" in res.text

def test_summary_top_resources(client, auth_headers):
    upload(client, auth_headers)
    body = client.get("/costs/summary", headers=auth_headers).json()
    resources = body["by_resource"]
    assert resources[0]["resource_id"] == "i-001"
    assert Decimal(resources[0]["cost"]) == Decimal("10.50")
    assert resources[0]["project_tag"] == "web-app"
    assert resources[1]["project_tag"] is None


def test_summary_resources_limited_to_ten(client, auth_headers):
    header = "date,service,region,resource_id,cost_usd,project_tag\n"
    rows = "".join(
        f"2026-11-01,Amazon EC2,ap-south-1,i-{n:03d},{n + 1}.00,web\n" for n in range(15)
    )
    upload(client, auth_headers, header + rows)
    resources = client.get("/costs/summary", headers=auth_headers).json()["by_resource"]
    assert len(resources) == 10
    assert Decimal(resources[0]["cost"]) == Decimal("15.00")

def test_chart_library_is_served_locally(client):
    res = client.get("/static/chart.umd.min.js")
    assert res.status_code == 200
    assert len(res.content) > 50_000