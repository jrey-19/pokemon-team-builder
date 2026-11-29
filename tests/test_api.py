from fastapi.testclient import TestClient
import pytest

from pkmn_teambuilder.api import app


def test_health():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_pokemon_filters_and_pagination(tb):
    filters = [
        {"field": "type", "op": "=", "value": "fire"},
        {"field": "speed", "op": ">=", "value": 100},
    ]
    expected = tb.find_pokemon(filters)

    with TestClient(app) as client:
        response = client.get(
            "/pokemon",
            params={
                "type": "fire",
                "min_speed": 100,
                "limit": 5,
                "offset": 5,
            },
        )

    assert response.status_code == 200
    data = response.json()
    assert data["items"] == expected[5:10]
    assert data["total"] == len(expected)
    assert data["limit"] == 5
    assert data["offset"] == 5


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
        {"min_speed": -1},
        {"min_speed": "fast"},
    ],
)
def test_pokemon_rejects_invalid_parameters(params):
    with TestClient(app) as client:
        response = client.get("/pokemon", params=params)

    assert response.status_code == 422


def test_pokemon_no_matches():
    with TestClient(app) as client:
        response = client.get(
            "/pokemon", params={"name": "not-a-pokemon"}
        )

    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0

def test_pokemon_moves(pid):
    pokemon_id = pid("charizard")

    with TestClient(app) as client:
        response = client.get(f"/pokemon/{pokemon_id}/moves")

    assert response.status_code == 200
    moves = response.json()
    flamethrower = next(
        move for move in moves
        if move["name"] == "flamethrower"
    )
    assert flamethrower["type"] == "fire"
    assert flamethrower["damage_class"] == "special"


def test_pokemon_moves_unknown_id():
    with TestClient(app) as client:
        response = client.get("/pokemon/999999/moves")

    assert response.status_code == 404
    assert response.json()["detail"] == "No such pokemon id: 999999"


def test_pokemon_moves_invalid_id():
    with TestClient(app) as client:
        response = client.get("/pokemon/not-an-id/moves")
    assert response.status_code == 422

def test_analyze_team(pid):
    charizard = pid("charizard")

    with TestClient(app) as client:
        response = client.post("/team/analyze", json={
            "team": [charizard],
        })

    assert response.status_code == 200
    data = response.json()
    member = data["members"][str(charizard)]

    assert member["weak_to"]["rock"] == 4.0
    assert "ground" in member["immune_to"]
    assert "grass" in data["offense"]
    assert "water" in data["gaps"]
    assert set(data["offense"]).isdisjoint(data["gaps"])


def test_analyze_team_chosen_moves(pid):
    charizard = pid("charizard")

    with TestClient(app) as client:
        response = client.post("/team/analyze", json={
            "team": [charizard],
            "moves": {str(charizard): ["earthquake"]},
        })

    assert response.status_code == 200
    data = response.json()
    assert data["members"][str(charizard)]["attacking_types"] == ["ground"]
    assert data["offense"] == [
        "electric", "fire", "poison", "rock", "steel",
    ]


@pytest.mark.parametrize(
    "body",
    [
        {"team": []},
        {"team": [1, 2, 3, 4, 5, 6, 7]},
        {"team": [1, 1]},
        {"team": [999999]},
        {"team": ["not-an-id"]},
    ],
)
def test_analyze_team_rejects_invalid_team(body):
    with TestClient(app) as client:
        response = client.post("/team/analyze", json=body)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "move_names",
    [
        [],
        ["not-a-move"],
        ["earthquake", "earthquake"],
        ["a", "b", "c", "d", "e"],
    ],
)
def test_analyze_team_rejects_invalid_moves(pid, move_names):
    charizard = pid("charizard")

    with TestClient(app) as client:
        response = client.post("/team/analyze", json={
            "team": [charizard],
            "moves": {str(charizard): move_names},
        })

    assert response.status_code == 422


def test_analyze_team_rejects_moves_outside_team(pid):
    charizard = pid("charizard")
    bulbasaur = pid("bulbasaur")

    with TestClient(app) as client:
        response = client.post("/team/analyze", json={
            "team": [charizard],
            "moves": {str(bulbasaur): ["tackle"]},
        })

    assert response.status_code == 422