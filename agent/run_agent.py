
import sys
from pathlib import Path
import json

# Add the main project directory to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.lead_analyzer import analyze_lead
from database.db_manager import initialize_database, save_lead


def run_leadpilot(lead):
    """Analyze a lead and save its result."""

    print("\nAnalyzing lead...")

    initialize_database()

    analysis = analyze_lead(lead)

    lead_id = save_lead(lead, analysis)

    print("\nAI Analysis:")
    print(json.dumps(analysis.model_dump(), indent=2))

    print(f"\nLeadPilot completed! Lead ID: {lead_id}")


if __name__ == "__main__":

    sample_lead = {
        "name": "Sarah Chen",
        "company": "NovaMart eCommerce",
        "role": "Head of Growth",
        "budget": "$15,000/month",
        "timeline": "Within 2 weeks",
        "message": "We need a lead automation system urgently. Budget approved."
    }

    run_leadpilot(sample_lead)
