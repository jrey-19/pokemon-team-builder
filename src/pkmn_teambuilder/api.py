from fastapi import FastAPI, Depends, Query, HTTPException
from pydantic import BaseModel
from collections.abc import Iterator

from pkmn_teambuilder.db import get_connection
from pkmn_teambuilder.team_builder import TeamBuilder

app = FastAPI(title="Pokémon Team Builder")

def get_team_builder() -> Iterator[TeamBuilder]:
    conn = get_connection()
    try:
        yield TeamBuilder(conn)
    finally:
        conn.close()

class HealthResponse(BaseModel):
    status: str

class PokemonResponse(BaseModel):
    id: int
    name: str
    hp: int
    attack: int
    defense: int
    special_attack: int
    special_defense: int
    speed: int

class PokemonPage(BaseModel):
    items: list[PokemonResponse]
    total: int
    limit: int
    offset: int
    
class MoveResponse(BaseModel):
    name: str
    power: int | None
    accuracy: int | None
    pp: int | None
    type: str | None
    damage_class: str | None
    effect: str | None

@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")

@app.get("/pokemon", response_model=PokemonPage)
def list_pokemon(
    pokemon_type: str | None = Query(default=None, alias="type"),
    name: str | None = None,
    min_speed: int | None = Query(default=None, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    tb: TeamBuilder = Depends(get_team_builder),
) -> PokemonPage:
    filters = []

    if pokemon_type is not None:
        filters.append({
            "field": "type", "op": "=", "value": pokemon_type
        })

    if name is not None:
        filters.append({
            "field": "name", "op": "=", "value": name
        })

    if min_speed is not None:
        filters.append({
            "field": "speed", "op": ">=", "value": min_speed
        })

    matches = tb.find_pokemon(filters, limit=limit, offset=offset)

    return PokemonPage(
        items=[PokemonResponse(**pokemon) for pokemon in matches],
        total=tb.count_pokemon(filters),
        limit=limit,
        offset=offset,
    )
@app.get("/pokemon/{pokemon_id}/moves", response_model=list[MoveResponse])
def list_pokemon_moves(pokemon_id: int,tb: TeamBuilder = Depends(get_team_builder)) -> list[MoveResponse]:
    try:
        moves = tb.get_pokemon_moves(pokemon_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    return [MoveResponse(**move) for move in moves]