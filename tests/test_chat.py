from datetime import date, timedelta

import pytest

from app import llm
from app.rag import cosine, load_chunks

VOCAB = ["tag", "spike", "ec2", "nat", "s3", "log", "ebs"]


def fake_embed(texts):
    """A fake embedding: counts keywords, so retrieval is predictable in tests."""
    return [[float(t.lower().count(word)) for word in VOCAB] for t in texts]


@pytest.fixture()
def fake_llm(monkeypatch):
    calls = {"prompts": []}

    def fake_chat(messages, max_tokens=300):
        calls["prompts"].append(messages)
        return "Fake AI answer"

    monkeypatch.setattr("app.llm.embed", fake_embed)
    monkeypatch.setattr("app.llm.chat_completion", fake_chat)
    return calls


def ask(client, headers, question="Why did my EC2 cost spike?"):
    return client.post("/chat", headers=headers, json={"question": question})


def other_headers(client):
    creds = {"email": "viewer@example.com", "password": "password123"}
    client.post("/auth/register", json=creds)
    token = client.post(
        "/auth/login", data={"username": creds["email"], "password": creds["password"]}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def build_csv():
    lines = ["date,service,region,resource_id,cost_usd,project_tag"]
    for n in range(10):
        day = date(2026, 11, 1) + timedelta(days=n)
        ec2 = "40.00" if n == 9 else "5.00"
        lines.append(f"{day},Amazon EC2,ap-south-1,i-001,{ec2},web-app")
        lines.append(f"{day},Amazon S3,ap-south-1,bucket-1,1.00,")
    return "\n".join(lines) + "\n"


def upload(client, headers):
    client.post(
        "/costs/upload",
        headers=headers,
        files={"file": ("costs.csv", build_csv(), "text/csv")},
    )


def user_prompt(fake_llm):
    return fake_llm["prompts"][-1][1]["content"]


def test_chat_requires_login(client):
    assert client.post("/chat", json={"question": "hello there"}).status_code == 401


def test_chat_returns_answer_and_sources(client, auth_headers, fake_llm):
    res = ask(client, auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["answer"] == "Fake AI answer"
    assert body["ai_available"] is True
    assert len(body["sources"]) == 3
    assert "Investigating a sudden cost spike" in body["sources"]


def test_prompt_contains_users_findings(client, auth_headers, fake_llm):
    upload(client, auth_headers)
    ask(client, auth_headers)
    assert "Cost spike on i-001" in user_prompt(fake_llm)


def test_prompt_contains_guidance_section(client, auth_headers, fake_llm):
    ask(client, auth_headers)
    assert "GUIDANCE" in user_prompt(fake_llm)


def test_prompt_for_user_without_data(client, auth_headers, fake_llm):
    ask(client, auth_headers)
    assert "No cost data uploaded yet." in user_prompt(fake_llm)


def test_prompt_never_contains_another_users_data(client, auth_headers, fake_llm):
    upload(client, auth_headers)
    viewer = other_headers(client)
    ask(client, viewer)
    assert "i-001" not in user_prompt(fake_llm)


def test_llm_failure_falls_back_to_findings(client, auth_headers, fake_llm, monkeypatch):
    def broken(messages, max_tokens=300):
        raise llm.LLMError("down")

    monkeypatch.setattr("app.llm.chat_completion", broken)
    upload(client, auth_headers)
    body = ask(client, auth_headers).json()
    assert body["ai_available"] is False
    assert "unavailable" in body["answer"]
    assert "i-001" in body["answer"]


def test_everything_down_still_answers(client, auth_headers, monkeypatch):
    def broken(*args, **kwargs):
        raise llm.LLMError("down")

    monkeypatch.setattr("app.llm.embed", broken)
    monkeypatch.setattr("app.llm.chat_completion", broken)
    res = ask(client, auth_headers)
    assert res.status_code == 200
    assert res.json()["ai_available"] is False
    assert res.json()["sources"] == []


def test_too_short_question_rejected(client, auth_headers):
    assert ask(client, auth_headers, question="hi").status_code == 422


def test_reindex_requires_admin(client, auth_headers, fake_llm):
    viewer = other_headers(client)
    assert client.post("/chat/reindex", headers=viewer).status_code == 403


def test_admin_can_reindex(client, auth_headers, fake_llm):
    res = client.post("/chat/reindex", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["chunks_indexed"] == len(load_chunks())


def test_knowledge_file_is_split_into_chunks():
    chunks = load_chunks()
    assert len(chunks) >= 8
    assert all(title and body for title, body in chunks)


def test_cosine_similarity():
    assert cosine([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)
    assert cosine([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine([0, 0], [1, 1]) == 0.0