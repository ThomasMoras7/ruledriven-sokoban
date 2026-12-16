from fastapi.testclient import TestClient

from ruledriven_sokoban.api.main import app, get_store
from ruledriven_sokoban.daily import MemoryDailyStore

client = TestClient(app)
store = MemoryDailyStore()
app.dependency_overrides[get_store] = lambda: store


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
        "box_left",
        "target_left",
        "wall_left",
        "box_right",
        "target_right",
        "wall_right",
        "wall_behind",
        "box_behind",
        "target_behind",
        "box_on_target",
        "box_ahead_on_target",
        "always",
    }
    assert {option["value"] for option in body["actions"]} == {
        "move",
        "turn_right",
        "turn_left",
        "turn_around",
        "wait",
    }
    assert {option["value"] for option in body["condition_subjects"]} == {
        "box",
        "target",
        "wall",
        "box_on_target",
        "box_ahead_on_target",
        "boxes_on_target_at_least",
        "always",
    }
    assert [option["value"] for option in body["condition_directions"]] == [
        "ahead",
        "left",
        "right",
        "behind",
    ]
    wall = next(option for option in body["condition_subjects"] if option["value"] == "wall")
    assert wall["directions"] == ["ahead", "left", "right", "behind"]
    assert body["condition_counts"] == [1, 2, 3]
    assert body["max_condition_clauses"] == 4
    assert body["max_rules"] == 20


def test_every_catalog_direction_pair_runs_through_the_api() -> None:
    catalog = client.get("/api/catalog").json()
    for subject in catalog["condition_subjects"]:
        if subject["kind"] != "direction":
            continue
        for direction in subject["directions"]:
            response = client.post(
                "/api/run",
                json={
                    "ruleset": {
                        "name": "Catalog pair",
                        "version": 1,
                        "rules": [
                            {"when": f"{subject['value']}_{direction}", "then": "wait"},
                        ],
                    }
                },
            )
            assert response.status_code == 200, (subject["value"], direction, response.text)


def test_composite_ruleset_runs_through_the_api() -> None:
    payload = {
        "ruleset": {
            "name": "Composite",
            "version": 1,
            "rules": [
                {
                    "when": {"all": ["box_right", {"not": {"boxes_on_target_at_least": 1}}]},
                    "then": "turn_right",
                },
                {"when": {"any": ["wall_ahead", "box_left"]}, "then": "turn_left"},
                {"when": "always", "then": "move"},
            ],
        }
    }

    response = client.post("/api/run", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] in {"won", "stuck", "limit"}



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


def test_daily_endpoint_is_deterministic() -> None:
    first = client.get("/api/daily/easy", params={"day": "2026-12-15"})
    second = client.get("/api/daily/easy", params={"day": "2026-12-15"})

    assert first.status_code == 200
    assert first.json() == second.json()
    body = first.json()
    assert body["day"] == "2026-12-15"
    assert body["difficulty"] == "easy"
    assert len(body["boxes"]) == 1
    assert body["solution_ruleset"]["rules"]


def test_daily_endpoint_rejects_an_unknown_difficulty() -> None:
    response = client.get("/api/daily/nightmare")

    assert response.status_code == 422


def test_run_uses_the_daily_puzzle() -> None:
    daily = client.get("/api/daily/easy", params={"day": "2026-12-15"}).json()
    ruleset = client.get("/api/ruleset/default").json()

    response = client.post(
        "/api/run",
        json={"ruleset": ruleset, "day": daily["day"], "difficulty": daily["difficulty"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["frames"][0]["robot"] == daily["robot"]
    assert body["frames"][0]["boxes"] == daily["boxes"]
    assert len(body["frames"]) == body["ticks"] + 1


def test_daily_solution_ruleset_wins() -> None:
    daily = client.get("/api/daily/medium", params={"day": "2026-12-16"}).json()

    response = client.post(
        "/api/run",
        json={
            "ruleset": daily["solution_ruleset"],
            "day": daily["day"],
            "difficulty": daily["difficulty"],
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "won"


def test_run_rejects_a_day_without_a_difficulty() -> None:
    ruleset = client.get("/api/ruleset/default").json()

    response = client.post("/api/run", json={"ruleset": ruleset, "day": "2026-12-15"})

    assert response.status_code == 422


def test_run_rejects_an_unknown_difficulty() -> None:
    ruleset = client.get("/api/ruleset/default").json()

    response = client.post("/api/run", json={"ruleset": ruleset, "difficulty": "nightmare"})

    assert response.status_code == 422
