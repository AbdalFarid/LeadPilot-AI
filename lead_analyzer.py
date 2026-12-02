"""
LeadPilot AI — Lead Analyzer
Takes a raw lead and returns a structured analysis:
score, category, reasoning, and recommended next action.
"""

import os
import json
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Preferred model — strong reasoning, fast, and available on Groq
MODEL = "openai/gpt-oss-120b",


# ---------- 1. Define the output shape ----------
class LeadAnalysis(BaseModel):
    score: int = Field(..., ge=0, le=100, description="Lead quality 0-100")
    category: str = Field(..., description="HOT, WARM, or COLD")
    reasoning: str = Field(..., description="Short explanation of the score")
    next_action: str = Field(..., description="Single recommended next step")


# ---------- 2. The system prompt ----------
SYSTEM_PROMPT = """You are LeadPilot AI, an expert B2B sales analyst.
Given a lead's details, you must:
- Score the lead from 0 to 100 based on fit, budget signals, urgency, and intent.
- Classify as HOT (75-100), WARM (40-74), or COLD (0-39).
- Explain your reasoning in 2-3 concise sentences.
- Recommend ONE concrete next action for the sales team.

Return ONLY valid JSON matching this schema:
{
  "score": <int 0-100>,
  "category": "HOT" | "WARM" | "COLD",
  "reasoning": "<string>",
  "next_action": "<string>"
}
Do not wrap the JSON in markdown. Do not add commentary."""


# ---------- 3. Main function ----------
def analyze_lead(lead: dict) -> LeadAnalysis:
    """Analyze a single lead and return a structured result."""
    user_msg = f"""Analyze this lead:

Name: {lead.get('name', 'Unknown')}
Company: {lead.get('company', 'Unknown')}
Role: {lead.get('role', 'Unknown')}
Budget: {lead.get('budget', 'Unknown')}
Timeline: {lead.get('timeline', 'Unknown')}
Message: {lead.get('message', '')}
"""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.3,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content
    data = json.loads(raw)
    return LeadAnalysis(**data)


# ---------- 4. Quick manual test ----------
if __name__ == "__main__":
    sample_lead = {
        "name": "Sarah Chen",
        "company": "NovaMart eCommerce",
        "role": "Head of Growth",
        "budget": "$15,000/mo",
        "timeline": "Within 2 weeks",
        "message": "We need a lead automation system before Black Friday. Budget approved, ready to start immediately.",
    }

    result = analyze_lead(sample_lead)
    print(json.dumps(result.model_dump(), indent=2))