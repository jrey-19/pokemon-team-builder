from fastapi import FastAPI, Depends, Query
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


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")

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