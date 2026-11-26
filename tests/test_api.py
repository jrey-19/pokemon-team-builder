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