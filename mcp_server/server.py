
import sys
import json
import sqlite3
from pathlib import Path

from mcp.server import MCPServer

# Make the project root accessible
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import LeadPilot modules
from agent.lead_analyzer import (
    LeadAnalysis,
    analyze_lead as analyze_with_ai
)
from database.db_manager import (
    initialize_database,
    save_lead,
    get_all_leads,
    update_lead,
    delete_lead
)

# Create MCP server
mcp = MCPServer("LeadPilot AI")


# --------------------------------------------------
# INPUT VALIDATION HELPERS
# --------------------------------------------------

ALLOWED_UPDATE_FIELDS = {
    "name",
    "company",
    "role",
    "budget",
    "timeline",
    "message"
}

MAX_FIELD_LENGTH = 2000


def validate_lead_id(lead_id):
    """Ensure the lead ID is a positive integer."""

    if isinstance(lead_id, bool) or not isinstance(lead_id, int):
        raise ValueError("Lead ID must be an integer.")

    if lead_id <= 0:
        raise ValueError("Lead ID must be greater than zero.")

    return lead_id


def validate_lead_fields(lead):
    """Validate lead text fields."""

    for field, value in lead.items():

        if not isinstance(value, str):
            raise ValueError(f"{field} must contain text.")

        value = value.strip()

        if field == "name" and not value:
            raise ValueError("Lead name cannot be empty.")

        if len(value) > MAX_FIELD_LENGTH:
            raise ValueError(
                f"{field} exceeds the maximum length of "
                f"{MAX_FIELD_LENGTH} characters."
            )

        lead[field] = value

    return lead


def validate_update_fields(updates):
    """Validate fields before updating a lead."""

    if not updates:
        raise ValueError("No update fields were provided.")

    invalid_fields = set(updates.keys()) - ALLOWED_UPDATE_FIELDS

    if invalid_fields:
        raise ValueError(
            f"Unsupported update fields: {', '.join(invalid_fields)}"
        )

    validated_updates = {}

    for field, value in updates.items():

        if not isinstance(value, str):
            raise ValueError(f"{field} must contain text.")

        value = value.strip()

        if not value:
            raise ValueError(f"{field} cannot be empty.")

        if len(value) > MAX_FIELD_LENGTH:
            raise ValueError(
                f"{field} exceeds the maximum length of "
                f"{MAX_FIELD_LENGTH} characters."
            )

        validated_updates[field] = value

    return validated_updates


# --------------------------------------------------
# TOOL 1: CREATE A NEW LEAD
# --------------------------------------------------


@mcp.tool()
def create_lead(
    name: str,
    company: str = "",
    role: str = "",
    budget: str = "",
    timeline: str = "",
    message: str = "",
    analysis_json: str = ""
) -> str:
    """Save a lead using its previously generated AI analysis."""

    lead = {
        "name": name,
        "company": company,
        "role": role,
        "budget": budget,
        "timeline": timeline,
        "message": message
    }

    try:
        validate_lead_fields(lead)
        initialize_database()

        from database.db_manager import find_duplicate_lead

        duplicate = find_duplicate_lead(name, company)

        if duplicate:
            return json.dumps({
                "success": False,
                "duplicate": True,
                "message": (
                    f"This lead already exists! "
                    f"{duplicate[1]} from {duplicate[2]} "
                    f"has Lead ID: {duplicate[0]}."
                ),
                "existing_lead_id": duplicate[0]
            }, indent=2)

        if not analysis_json:
            raise ValueError("Original AI analysis is required.")

        analysis_data = json.loads(analysis_json)
        analysis = LeadAnalysis.model_validate(analysis_data)

        expected_categories = {
            0: "COLD",
            40: "WARM",
            75: "HOT"
        }

        expected_category = (
            "HOT" if analysis.score >= 75
            else "WARM" if analysis.score >= 40
            else "COLD"
        )

        if analysis.category != expected_category:
            raise ValueError(
                "Analysis category does not match its score."
            )

        lead_id = save_lead(lead, analysis)

        return json.dumps({
            "success": True,
            "duplicate": False,
            "message": "Lead saved successfully.",
            "lead_id": lead_id,
            "lead": lead,
            "analysis": analysis.model_dump()
        }, indent=2)

    except (ValueError, json.JSONDecodeError) as error:
        return json.dumps({
            "success": False,
            "message": str(error)
        }, indent=2)

# --------------------------------------------------
# TOOL 2: RETRIEVE ALL SAVED LEADS
# --------------------------------------------------

@mcp.tool()
def get_all_saved_leads() -> str:
    """Retrieve all saved leads from the database."""

    initialize_database()
    leads = get_all_leads()

    columns = [
        "id", "name", "company", "role", "budget",
        "timeline", "message", "score", "category",
        "reasoning", "next_action", "created_at"
    ]
    results = [dict(zip(columns, lead)) for lead in leads]

    results.sort(
        key=lambda lead: lead["score"],
        reverse=True
    )

    return json.dumps(results, indent=2)
# --------------------------------------------------
# TOOL 3: ANALYZE A LEAD WITHOUT SAVING
# --------------------------------------------------

@mcp.tool()
def analyze_new_lead(
    name: str,
    company: str = "",
    role: str = "",
    budget: str = "",
    timeline: str = "",
    message: str = ""
) -> str:
    """Analyze a new lead without saving it."""

    lead = {
        "name": name,
        "company": company,
        "role": role,
        "budget": budget,
        "timeline": timeline,
        "message": message
    }

    validate_lead_fields(lead)
    analysis = analyze_with_ai(lead)

    return json.dumps({
        "lead": lead,
        "analysis": analysis.model_dump()
    }, indent=2)



# --------------------------------------------------
# TOOL 4: UPDATE AN EXISTING LEAD
# --------------------------------------------------

@mcp.tool()
def update_existing_lead(
    lead_id: int,
    name: str = None,
    company: str = None,
    role: str = None,
    budget: str = None,
    timeline: str = None,
    message: str = None,
    user_approved: bool = False
) -> str:
    """Update a lead only when the user has explicitly approved the update."""

    try:
        validate_lead_id(lead_id)

        if user_approved is not True:
            return json.dumps({
                "success": False,
                "approval_required": True,
                "message": (
                    f"Updating Lead ID {lead_id} requires explicit "
                    "user approval. Ask the user before proceeding."
                )
            }, indent=2)

        updates = {
            "name": name,
            "company": company,
            "role": role,
            "budget": budget,
            "timeline": timeline,
            "message": message
        }

        updates = {
            key: value
            for key, value in updates.items()
            if value is not None
        }

        updates = validate_update_fields(updates)

        initialize_database()
        success = update_lead(lead_id, **updates)

        if success:
            return json.dumps({
                "success": True,
                "message": f"Lead ID {lead_id} updated successfully."
            }, indent=2)

        return json.dumps({
            "success": False,
            "message": f"No lead found with ID {lead_id}."
        }, indent=2)

    except ValueError as error:
        return json.dumps({
            "success": False,
            "message": str(error)
        }, indent=2)

    except sqlite3.Error as error:
        return json.dumps({
            "success": False,
            "message": f"Database error while updating lead: {error}"
        }, indent=2)

# --------------------------------------------------
# TOOL 5: DELETE AN EXISTING LEAD
# --------------------------------------------------

@mcp.tool()
def delete_existing_lead(
    lead_id: int,
    user_approved: bool = False
) -> str:
    """Delete a lead only when the user has explicitly approved deletion."""

    try:
        validate_lead_id(lead_id)

        if user_approved is not True:
            return json.dumps({
                "success": False,
                "approval_required": True,
                "message": (
                    f"Deletion of Lead ID {lead_id} requires explicit "
                    "user approval. Ask the user before proceeding."
                )
            }, indent=2)

        initialize_database()
        success = delete_lead(lead_id)

        if success:
            return json.dumps({
                "success": True,
                "message": f"Lead ID {lead_id} deleted successfully."
            }, indent=2)

        return json.dumps({
            "success": False,
            "message": f"No lead found with ID {lead_id}."
        }, indent=2)

    except ValueError as error:
        return json.dumps({
            "success": False,
            "message": str(error)
        }, indent=2)
    except sqlite3.Error as error:
        return json.dumps({
            "success": False,
            "message": f"Database error while deleting lead: {error}"
        }, indent=2)

# --------------------------------------------------
# START MCP SERVER
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run()
