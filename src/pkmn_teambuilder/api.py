from fastapi import FastAPI, Depends, Query, HTTPException
from pydantic import BaseModel, Field, model_validator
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

class TeamAnalyzeRequest(BaseModel):
    team: list[int] = Field(min_length=1, max_length=6)
    moves: dict[int, list[str]] | None = None

    @model_validator(mode="after")
    def validate_team_moves(self):
        if len(self.team) != len(set(self.team)):
            raise ValueError("team must not contain duplicate Pokemon IDs")

        if self.moves is not None:
            extra_ids = set(self.moves) - set(self.team)
            if extra_ids:
                raise ValueError(
                    f"moves contains IDs outside the team: {sorted(extra_ids)}"
                )

            for pokemon_id, names in self.moves.items():
                if not 1 <= len(names) <= 4:
                    raise ValueError(
                        f"Pokemon {pokemon_id} must have 1 to 4 chosen moves"
                    )
                if len(names) != len(set(names)):
                    raise ValueError(
                        f"Pokemon {pokemon_id} has duplicate chosen moves"
                    )

        return self

class TeamMemberResponse(BaseModel):
    name: str
    types: list[str]
    attacking_types: list[str]
    weak_to: dict[str, float]
    resists: dict[str, float]
    immune_to: list[str]
    super_effective_against: list[str]
    not_very_effective_against: list[str]
    no_effect_against: list[str]


class TeamAnalyzeResponse(BaseModel):
    defense: dict[int, dict[str, float]]
    offense: list[str]
    members: dict[int, TeamMemberResponse]
    gaps: list[str]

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

@app.post("/team/analyze", response_model=TeamAnalyzeResponse)
def analyze_team(
    request: TeamAnalyzeRequest, tb: TeamBuilder = Depends(get_team_builder)) -> TeamAnalyzeResponse:
    try:
        report = tb.team_type_coverage(
            request.team,
            moves=request.moves,
        )
        gaps = tb.suggest_coverage_gaps(
            request.team,
            moves=request.moves,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    return TeamAnalyzeResponse(**report, gaps=gaps)