
import sys
import json
import os
from pathlib import Path

import anyio
from dotenv import load_dotenv
from groq import Groq, APIError
from mcp import Client, StdioServerParameters


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

groq_client = Groq(api_key=api_key)
MODEL = "openai/gpt-oss-120b"

server_parameters = StdioServerParameters(
    command=sys.executable,
    args=[str(PROJECT_ROOT / "mcp_server" / "server.py")]
)


# --------------------------------------------------
# GROQ TOOL DEFINITIONS
# --------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_all_saved_leads",
            "description": "Retrieve all saved leads from the database.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_new_lead",
            "description": "Analyze a new lead without saving it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "company": {"type": "string"},
                    "role": {"type": "string"},
                    "budget": {"type": "string"},
                    "timeline": {"type": "string"},
                    "message": {"type": "string"}
                },
                "required": ["name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_existing_lead",
            "description": (
                "Prepare an update to an existing lead. "
                "This does not execute the update. "
                "The user must confirm it in the application."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "lead_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "company": {"type": "string"},
                    "role": {"type": "string"},
                    "budget": {"type": "string"},
                    "timeline": {"type": "string"},
                    "message": {"type": "string"}
                },
                "required": ["lead_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "delete_existing_lead",
            "description": (
                "Prepare deletion of an existing lead. "
                "This does not execute deletion. "
                "The user must confirm it in the application."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "lead_id": {"type": "integer"}
                },
                "required": ["lead_id"]
            }
        }
    }
]


# --------------------------------------------------
# MAIN MCP AGENT
# --------------------------------------------------

async def run_mcp_agent(user_message):

    messages = [
        {
            "role": "system",
            "content": (
                "You are LeadPilot AI, a sales lead management assistant. "
                "Use MCP tools when users ask about saved leads or request "
                "analysis of a new lead. Only report facts returned by tools. "
                "Never invent missing lead details. Clearly identify missing "
                "information. Analyze new leads without saving them. "
                "When users request an update, prepare it using the update "
                "tool, but never execute it yourself. The application will "
                "ask the user for confirmation. Follow the same rule for "
                "deletion. Never claim an update, deletion, or save was "
                "completed unless the application confirms it."
            )
        },
        {
            "role": "user",
            "content": user_message
        }
    ]

    pending_lead = None
    pending_update = None
    pending_delete = None

    async with Client(server_parameters) as mcp_client:

     try:
            response = groq_client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.2,
                max_completion_tokens=1200
            )

     except APIError as error:
            return {
                "response": f"Groq API error: {error}",
                "pending_lead": None,
                "pending_update": None,
                "pending_delete": None
            }

     except Exception:
            return {
                "response": (
                    "An unexpected error occurred while contacting "
                    "the AI service. Please try again."
                ),
                "pending_lead": None,
                "pending_update": None,
                "pending_delete": None
            }

    assistant_message = response.choices[0].message

    if not assistant_message.tool_calls:
            return {
                "response": (
                    assistant_message.content
                    or "I could not generate a response."
                ),
                "pending_lead": None,
                "pending_update": None,
                "pending_delete": None
            }

        # Prevent multiple write actions in one response.
    action_tools = {
            "analyze_new_lead",
            "update_existing_lead",
            "delete_existing_lead"
        }

    requested_actions = [
            call for call in assistant_message.tool_calls
            if call.function.name in action_tools
        ]

    if len(requested_actions) > 1:
            return {
                "response": (
                    "I can prepare only one lead action at a time. "
                    "Please request one action first."
                ),
                "pending_lead": None,
                "pending_update": None,
                "pending_delete": None
            }

    messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

    allowed_tools = {
            "get_all_saved_leads",
            "analyze_new_lead",
            "update_existing_lead",
            "delete_existing_lead"
        }

    for tool_call in assistant_message.tool_calls:

            tool_name = tool_call.function.name

            if tool_name not in allowed_tools:
                raise ValueError(f"Tool not allowed: {tool_name}")

            tool_args = json.loads(
                tool_call.function.arguments or "{}"
            )
            tool_args = json.loads(
    tool_call.function.arguments or "{}"
)

            # --------------------------------------
            # PREPARE UPDATE - DO NOT EXECUTE
            # --------------------------------------

            if tool_name == "update_existing_lead":

                updates = {
                    key: value
                    for key, value in tool_args.items()
                    if key != "lead_id"
                }

                if not updates:
                    result_text = (
                        "No update fields were supplied. "
                        "Ask the user which field they want to change."
                    )
                else:
                    pending_update = tool_args.copy()

                    result_text = (
                        "Update prepared for user confirmation. "
                        "It has NOT been executed."
                    )

            # --------------------------------------
            # PREPARE DELETE - DO NOT EXECUTE
            # --------------------------------------

            elif tool_name == "delete_existing_lead":

                pending_delete = tool_args.copy()

                result_text = (
                    "Deletion prepared for user confirmation. "
                    "It has NOT been executed."
                )

            # --------------------------------------
            # CALL READ / ANALYSIS MCP TOOLS
            # --------------------------------------

            else:

                async with Client(server_parameters) as mcp_client:

                    tool_result = await mcp_client.call_tool(
                        tool_name,
                        tool_args
                    )
                result_text = "\n".join(
                    item.text
                    for item in tool_result.content
                    if hasattr(item, "text")
                )

                if tool_result.is_error:
                    result_text = "MCP tool error: " + result_text

                # Preserve the original AI analysis.
                if tool_name == "analyze_new_lead" and not tool_result.is_error:

                    try:
                        analysis_result = json.loads(result_text)

                        if (
                            "lead" in analysis_result
                            and "analysis" in analysis_result
                        ):
                            pending_lead = {
                                **analysis_result["lead"],
                                "analysis": analysis_result["analysis"]
                            }

                    except (json.JSONDecodeError, TypeError):
                        pending_lead = None

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": result_text
            })
    try:
            final_response = groq_client.chat.completions.create(
                model=MODEL,
                messages=messages,
                temperature=0.2,
                max_completion_tokens=1200
            )

            response_text = (
                final_response.choices[0].message.content
                or "I could not generate a response."
            )

    except APIError as error:
            response_text = f"Groq API error while generating the final response: {error}"

    except Exception:
            response_text = (
                "The AI service encountered an unexpected error "
                "while generating the final response."
            )

    return {
            "response":response_text,
            "pending_lead": pending_lead,
            "pending_update": pending_update,
            "pending_delete": pending_delete
        }


# --------------------------------------------------
# PUBLIC AGENT FUNCTIONS
# --------------------------------------------------

def ask_leadpilot_with_context(question):
    return anyio.run(run_mcp_agent, question)


def ask_leadpilot(question):
    result = ask_leadpilot_with_context(question)
    return result["response"]


# --------------------------------------------------
# SAVE LEAD THROUGH MCP
# --------------------------------------------------

async def _save_lead_via_mcp(lead):

    lead_data = lead.copy()

    analysis = lead_data.pop("analysis", None)

    if not analysis:
        raise ValueError(
            "AI analysis is missing. Analyze the lead before saving."
        )

    lead_data["analysis_json"] = json.dumps(analysis)

    async with Client(server_parameters) as mcp_client:

        result = await mcp_client.call_tool(
            "create_lead",
            lead_data
        )

        result_text = "\n".join(
            item.text
            for item in result.content
            if hasattr(item, "text")
        )

        if result.is_error:
            raise RuntimeError(result_text)

        return result_text


def save_lead_via_mcp(lead):
    return anyio.run(_save_lead_via_mcp, lead)




# --------------------------------------------------
# UPDATE LEAD THROUGH MCP
# --------------------------------------------------

async def _update_lead_via_mcp(lead_id, updates, user_approved=False):

    if user_approved is not True:
        raise PermissionError(
            "Explicit user approval is required to update a lead."
        )

    arguments = {
        "lead_id": lead_id,
        **updates,
        "user_approved": True
    }

    async with Client(server_parameters) as mcp_client:

        result = await mcp_client.call_tool(
            "update_existing_lead",
            arguments
        )

        result_text = "\n".join(
            item.text
            for item in result.content
            if hasattr(item, "text")
        )

        if result.is_error:
            raise RuntimeError(result_text)

        return result_text


def update_lead_via_mcp(lead_id, updates, user_approved=False):
    if user_approved is not True:
        raise PermissionError(
            "Explicit user approval is required to update a lead."
        )

    return anyio.run(
        _update_lead_via_mcp,
        lead_id,
        updates,
        user_approved
    )


# --------------------------------------------------
# DELETE LEAD THROUGH MCP
# --------------------------------------------------

async def _delete_lead_via_mcp(lead_id, user_approved=False):

    if user_approved is not True:
        raise PermissionError(
            "Explicit user approval is required to delete a lead."
        )

    arguments = {
        "lead_id": lead_id,
        "user_approved": True
    }

    async with Client(server_parameters) as mcp_client:

        result = await mcp_client.call_tool(
            "delete_existing_lead",
            arguments
        )

        result_text = "\n".join(
            item.text
            for item in result.content
            if hasattr(item, "text")
        )

        if result.is_error:
            raise RuntimeError(result_text)

        return result_text


def delete_lead_via_mcp(lead_id, user_approved=False):
    if user_approved is not True:
        raise PermissionError(
            "Explicit user approval is required to delete a lead."
        )

    return anyio.run(
        _delete_lead_via_mcp,
        lead_id,
        user_approved
    )
# --------------------------------------------------
# COMMAND LINE TEST
# --------------------------------------------------

if __name__ == "__main__":

    question = input("You: ")

    print("\nLeadPilot AI is thinking...\n")

    answer = ask_leadpilot(question)

    print("LeadPilot AI:")
    print(answer)
