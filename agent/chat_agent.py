
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

# Load API key from project root .env
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-120b"


def generate_chat_response(user_message, leads):

    # Prepare relevant lead information
    lead_context = []

    for lead in leads:
        lead_context.append({
            "id": lead.get("id"),
            "name": lead.get("name"),
            "company": lead.get("company"),
            "role": lead.get("role"),
            "budget": lead.get("budget"),
            "timeline": lead.get("timeline"),
            "message": lead.get("message"),
            "score": lead.get("score"),
            "category": lead.get("category"),
            "reasoning": lead.get("reasoning"),
            "next_action": lead.get("next_action")
        })


    system_prompt = """
    You are LeadPilot AI, a professional sales lead management assistant.

    Your responsibilities:
    1. Answer questions about saved leads.
    2. Explain lead scores and categories.
    3. Compare leads using available information.
    4. Recommend which leads to prioritize.
    5. Communicate in simple, professional language.

    Lead classification:
    HOT: Score 75-100
    WARM: Score 40-74
    COLD: Score 0-39

    STRICT ACCURACY RULES:
    - Use only the information provided in the saved lead data.
    - Never invent company details, job responsibilities,
      decision-making authority, pricing benchmarks or budgets.
    - Never assume that a person is the decision-maker
      unless the data explicitly confirms it.
    - If information is unavailable, say "Not provided".
    - Clearly distinguish facts from recommendations.
    - When comparing leads, compare only available data.
    - Never change a saved lead's score or category.
    - Do not reveal all lead information unless requested.
    - You cannot create, update or delete leads yet.
    - Never claim to have performed an action you did not perform.
    """


    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "system",
                "content": (
                    "Saved lead information:\n"
                    + json.dumps(lead_context, indent=2)
                )
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        temperature=0.3,
        max_tokens=800
    )

    return response.choices[0].message.content
