from pkmn_teambuilder.ai import build_team_context
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pkmn_teambuilder.ai import explain_team

def test_build_team_context_with_moves(tb, pid):
    charizard = pid("charizard")
    moves = {charizard: ["earthquake"]}

    context = build_team_context(tb, [charizard], moves=moves)

    member = context["analysis"]["members"][charizard]
    assert member["weak_to"]["rock"] == 4.0
    assert member["attacking_types"] == ["ground"]

    assert context["selected_moves"] == moves
    assert len(context["move_details"]) == 1
    assert context["move_details"][0]["name"] == "earthquake"
    assert context["move_details"][0]["type"] == "ground"
    assert "electric" not in context["coverage_gaps"]


def test_build_team_context_without_moves(tb, pid):
    charizard = pid("charizard")

    context = build_team_context(tb, [charizard])

    assert context["selected_moves"] == {}
    assert context["move_details"] == []
    assert context["analysis"]["members"][charizard][
        "attacking_types"
    ] == ["fire", "flying"]

def test_explain_team_sends_database_context(tb, pid):
    charizard = pid("charizard")
    client = Mock()
    client.responses.create.return_value = SimpleNamespace(
        status="completed",
        output_text="Charizard is weak to rock.",
    )

    result = explain_team(
        tb,
        [charizard],
        client=client,
        model="openai/gpt-oss-20b",
    )

    assert result == "Charizard is weak to rock."
    client.responses.create.assert_called_once()

    request = client.responses.create.call_args.kwargs
    context = json.loads(request["input"])

    assert request["model"] == "openai/gpt-oss-20b"
    member = context["analysis"]["members"][str(charizard)]
    assert member["weak_to"]["rock"] == 4.0
    assert member["immune_to"] == ["ground"]


@pytest.mark.parametrize(
    "status, text",
    [
        ("incomplete", "Partial explanation"),
        ("completed", ""),
        ("completed", "   "),
    ],
)
def test_explain_team_rejects_unusable_response(tb, pid, status, text):
    client = Mock()
    client.responses.create.return_value = SimpleNamespace(
        status=status,
        output_text=text,
    )

    with pytest.raises(RuntimeError, match="complete explanation"):
        explain_team(
            tb,
            [pid("charizard")],
            client=client,
        )