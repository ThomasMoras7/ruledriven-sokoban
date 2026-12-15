from fastapi.testclient import TestClient

from ruledriven_sokoban.api.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_puzzle_endpoint() -> None:
    body = client.get("/api/puzzle").json()

    assert body["id"] == "poc-01"
    assert body["width"] == 9
    assert len(body["boxes"]) == len(body["targets"]) == 1


def test_catalog_lists_the_rule_vocabulary() -> None:
    body = client.get("/api/catalog").json()

    assert {option["value"] for option in body["conditions"]} == {
        "box_ahead",
        "wall_ahead",
        "target_ahead",
        "always",
    }
    assert {option["value"] for option in body["actions"]} == {
        "move",
        "turn_right",
        "turn_left",
        "wait",
    }
    assert body["max_rules"] == 20


def test_starter_ruleset_solves_through_the_api() -> None:
    ruleset = client.get("/api/ruleset/default").json()

    response = client.post("/api/run", json={"ruleset": ruleset})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "won"
    assert len(body["frames"]) == body["ticks"] + 1


def test_invalid_rule_is_rejected() -> None:
    payload = {
        "ruleset": {
            "name": "Bad",
            "version": 1,
            "rules": [{"when": "always", "then": "dance"}],
        }
    }

    response = client.post("/api/run", json=payload)

    assert response.status_code == 422
    assert "Unknown action" in response.json()["detail"]
