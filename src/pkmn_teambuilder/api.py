from fastapi import FastAPI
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