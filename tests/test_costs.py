from decimal import Decimal

VALID_CSV = (
    "date,service,region,resource_id,cost_usd,project_tag\n"
    "2026-11-01,Amazon EC2,ap-south-1,i-001,10.50,web-app\n"
    "2026-11-02,Amazon S3,ap-south-1,bucket-1,1.25,\n"
)


def upload(client, headers, content, name="costs.csv"):
    return client.post(
        "/costs/upload",
        headers=headers,
        files={"file": (name, content, "text/csv")},
    )


def test_upload_requires_login(client):
    res = client.post(
        "/costs/upload", files={"file": ("costs.csv", VALID_CSV, "text/csv")}
    )
    assert res.status_code == 401


def test_valid_upload_imports_rows(client, auth_headers):
    res = upload(client, auth_headers, VALID_CSV)
    assert res.status_code == 201
    body = res.json()
    assert body["rows_imported"] == 2
    assert Decimal(body["total_cost"]) == Decimal("11.75")
    assert body["date_from"] == "2026-11-01"
    assert body["date_to"] == "2026-11-02"


def test_blank_tag_is_stored_as_null(client, auth_headers):
    upload(client, auth_headers, VALID_CSV)
    rows = client.get("/costs", headers=auth_headers).json()
    untagged = [r for r in rows if r["resource_id"] == "bucket-1"]
    assert untagged[0]["project_tag"] is None


def test_non_csv_filename_rejected(client, auth_headers):
    res = upload(client, auth_headers, VALID_CSV, name="costs.txt")
    assert res.status_code == 400


def test_missing_column_rejected(client, auth_headers):
    bad = "date,service,region,resource_id\n2026-11-01,Amazon EC2,ap-south-1,i-001\n"
    res = upload(client, auth_headers, bad)
    assert res.status_code == 422
    assert "cost_usd" in str(res.json()["detail"])


def test_bad_date_reports_line_number(client, auth_headers):
    bad = VALID_CSV + "not-a-date,Amazon EC2,ap-south-1,i-002,3.00,web-app\n"
    res = upload(client, auth_headers, bad)
    assert res.status_code == 422
    assert "Line 4" in str(res.json()["detail"])


def test_bad_cost_rejected(client, auth_headers):
    bad = VALID_CSV + "2026-11-03,Amazon EC2,ap-south-1,i-002,abc,web-app\n"
    assert upload(client, auth_headers, bad).status_code == 422


def test_header_only_file_rejected(client, auth_headers):
    header_only = "date,service,region,resource_id,cost_usd,project_tag\n"
    assert upload(client, auth_headers, header_only).status_code == 422


def test_invalid_upload_saves_nothing(client, auth_headers):
    bad = VALID_CSV + "not-a-date,Amazon EC2,ap-south-1,i-002,3.00,web-app\n"
    upload(client, auth_headers, bad)
    assert client.get("/costs", headers=auth_headers).json() == []


def test_users_only_see_their_own_costs(client, auth_headers):
    upload(client, auth_headers, VALID_CSV)

    other = {"email": "other@example.com", "password": "password123"}
    client.post("/auth/register", json=other)
    token = client.post(
        "/auth/login", data={"username": other["email"], "password": other["password"]}
    ).json()["access_token"]
    other_headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/costs", headers=other_headers).json() == []
    assert len(client.get("/costs", headers=auth_headers).json()) == 2


def test_delete_clears_own_costs(client, auth_headers):
    upload(client, auth_headers, VALID_CSV)
    res = client.delete("/costs", headers=auth_headers)
    assert res.json() == {"deleted": 2}
    assert client.get("/costs", headers=auth_headers).json() == []