from pathlib import Path
import os
from dotenv import load_dotenv
from openai import OpenAI

from pkmn_teambuilder.ai import explain_team
from pkmn_teambuilder.db import get_connection
from pkmn_teambuilder.team_builder import TeamBuilder


def main():
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env", encoding="utf-8-sig")

    conn = get_connection()
    try:
        tb = TeamBuilder(conn)
        charizard = tb.find_pokemon([
            {"field": "name", "op": "=", "value": "charizard"}
        ])[0]["id"]

        with OpenAI(
            api_key=os.environ["GROQ_API_KEY"],
            base_url="https://api.groq.com/openai/v1",
        ) as client:
            explanation = explain_team(
                tb,
                [charizard],
                client=client,
                model="openai/gpt-oss-20b",
            )

        print(explanation)
    finally:
        conn.close()


if __name__ == "__main__":
    main()