
import sys
import json
from pathlib import Path
import traceback

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.mcp_agent import (
    ask_leadpilot_with_context,
    save_lead_via_mcp,
    update_lead_via_mcp,
    delete_lead_via_mcp
)

from database.db_manager import (
    initialize_database,
    get_all_leads
)

initialize_database()

st.markdown("""
<style>
/* --------------------------------
   PROFESSIONAL CHAT MESSAGE DESIGN
--------------------------------- */

/* General chat message layout */
[data-testid="stChatMessage"] {
    border-radius: 16px !important;
    padding: 18px !important;
    margin: 14px 0 !important;
    border: 1px solid #e2e8f0 !important;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
}
/* User message */
.stChatMessage:has(
    [aria-label="Chat message from user"]
) {
    background-color: #dbeafe !important;
    border: 1px solid #93c5fd !important;
    border-left: 5px solid #2563eb !important;
    border-radius: 16px !important;
    padding: 18px !important;
}

/* Assistant message */
.stChatMessage:has(
    [aria-label="Chat message from assistant"]
) {
    background-color: #f1f5f9 !important;
    border: 1px solid #cbd5e1 !important;
    border-left: 5px solid #475569 !important;
    border-radius: 16px !important;
    padding: 18px !important;
}
/* Chat message text */
[data-testid="stChatMessage"] p {
    color: #1e293b;
    line-height: 1.7;
    font-size: 14px;
}

/* Chat tables */
[data-testid="stChatMessage"] table {
    border-collapse: collapse;
    width: 100%;
    font-size: 13px;
}

[data-testid="stChatMessage"] th {
    background: #e2e8f0;
    color: #172554;
    padding: 10px;
    text-align: left;
}

[data-testid="stChatMessage"] td {
    padding: 10px;
    border-bottom: 1px solid #e2e8f0;
}

/* Chat input */
[data-testid="stChatInput"] textarea {
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)
# --------------------------------------------------
# AI ASSISTANT WELCOME PANEL
# --------------------------------------------------

st.html("""
<div style="
    background: linear-gradient(120deg, #111c32, #243f68);
    padding: 30px;
    border-radius: 16px;
    margin: 12px 0 24px 0;
    color: white;
">
    <div style="
        font-size: 12px;
        letter-spacing: 2px;
        color: #a9c7f5;
        font-weight: 600;
        margin-bottom: 12px;
    ">
        INTELLIGENT SALES ASSISTANT
    </div>

    <div style="
        font-size: 28px;
        font-weight: 700;
        color: white;
        margin-bottom: 10px;
    ">
        Your sales pipeline, powered by AI.
    </div>

    <div style="
        font-size: 15px;
        color: #d5e1f2;
        line-height: 1.6;
    ">
        Analyze prospects, manage leads and make smarter
        sales decisions with LeadPilot AI.
    </div>
</div>
""")

st.markdown("### What can I help you with?")

def load_leads():
    leads = get_all_leads()

    columns = [
        "id", "name", "company", "role", "budget",
        "timeline", "message", "score", "category",
        "reasoning", "next_action", "created_at"
    ]

    return [dict(zip(columns, lead)) for lead in leads]


def find_lead(lead_id):
    for lead in load_leads():
        if lead["id"] == lead_id:
            return lead
    return None

# Initialize chat history
if (
    "messages" not in st.session_state
    or not isinstance(st.session_state.messages, list)
):
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I'm LeadPilot AI. I can analyze new leads, "
                "save leads, retrieve saved leads, update leads, "
                "and delete leads with your confirmation. "
                "How can I help?"
            )
        }
    ]

# Pending actions
for key in (
    "pending_lead",
    "pending_update",
    "pending_delete"
):
    if key not in st.session_state:
        st.session_state[key] = None



# Display previous messages
for message in st.session_state.messages:

    if message["role"] == "user":
        with st.chat_message("user", avatar="🧑"):
            st.markdown(message["content"])

    else:
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(message["content"])

# --------------------------------------------------
# QUICK ACTIONS AND CHAT PROCESSING
# --------------------------------------------------

has_pending_action = any(
    st.session_state.get(key) is not None
    for key in (
        "pending_lead",
        "pending_update",
        "pending_delete"
    )
)

# Quick action buttons
st.markdown("### Quick actions")

col1, col2 = st.columns(2)

with col1:
    if st.button(
        "🔍 Analyze New Lead",
        use_container_width=True,
        disabled=has_pending_action,
        key="quick_analyze"
    ):
        st.session_state["quick_prompt"] = (
            "I want to analyze a new prospect. "
            "Please ask me for the prospect details."
        )
        st.rerun()

with col2:
    if st.button(
        "👥 View Saved Leads",
        use_container_width=True,
        disabled=has_pending_action,
        key="quick_view"
    ):
        st.session_state["quick_prompt"] = (
            "Show me all saved leads."
        )
        st.rerun()

col3, col4 = st.columns(2)

with col3:
    if st.button(
        "🔥 Find Hot Leads",
        use_container_width=True,
        disabled=has_pending_action,
        key="quick_hot"
    ):
        st.session_state["quick_prompt"] = (
            "Show me all HOT leads with their scores."
        )
        st.rerun()

with col4:
    if st.button(
        "📊 Pipeline Summary",
        use_container_width=True,
        disabled=has_pending_action,
        key="quick_summary"
    ):
        st.session_state["quick_prompt"] = (
            "Give me a summary of my saved lead pipeline."
        )
        st.rerun()


# Retrieve quick action prompt if available
quick_prompt = st.session_state.pop("quick_prompt", None)

# Chat input
typed_prompt = st.chat_input(
    "Complete or cancel the pending action first..."
    if has_pending_action
    else "Ask LeadPilot something...",
    disabled=has_pending_action
)

prompt = quick_prompt or typed_prompt


# Process message
if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user",avatar="🧑"):
        st.markdown(prompt)

    response = ""

    with st.chat_message("assistant",avatar="🤖"):
        try:
            with st.spinner("LeadPilot is thinking..."):
                result = ask_leadpilot_with_context(prompt)

            response = result["response"]

            if result.get("pending_lead"):
                st.session_state.pending_lead = result["pending_lead"]

            if result.get("pending_update"):
                st.session_state.pending_update = result["pending_update"]

            if result.get("pending_delete"):
                st.session_state.pending_delete = result["pending_delete"]

        except Exception as e:
            response = f"Something went wrong: {str(e)}"
            st.code(traceback.format_exc())

        st.markdown(response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

    st.rerun()


# --------------------------------------------------
# SAVE LEAD CONFIRMATION
# --------------------------------------------------

if st.session_state.pending_lead:

    st.divider()
    st.subheader("💾 Save this lead?")

    lead = st.session_state.pending_lead

    st.write(
        f"**Name:** {lead.get('name', 'Unknown')}  \n"
        f"**Company:** {lead.get('company', 'Not provided')}  \n"
        f"**Role:** {lead.get('role', 'Not provided')}"
    )

    st.info("The lead has been analyzed but has not been saved yet.")

    col1, col2 = st.columns(2)

    with col1:
        if st.button(
            "✅ Save Lead",
            type="primary",
            use_container_width=True,
            key="confirm_save_lead"
        ):
            try:
                with st.spinner("Saving lead..."):
                    save_result = save_lead_via_mcp(
                        st.session_state.pending_lead
                    )

                result_data = json.loads(save_result)

                if not isinstance(result_data, dict):
                    raise ValueError("Invalid response received from MCP.")

                if result_data.get("success") is True:

                    message = (
                        f"Lead saved successfully! "
                        f"Lead ID: {result_data.get('lead_id')}."
                    )

                    st.session_state.pending_lead = None

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": message
                    })

                    st.rerun()

                else:
                    error_message = result_data.get(
                        "message",
                        "Lead could not be saved."
                    )
                    st.error(f"Save failed: {error_message}")

            except Exception as e:
                st.error(f"Could not save lead: {str(e)}")

    with col2:
        if st.button(
            "❌ Cancel",
            use_container_width=True,
            key="cancel_save_lead"
        ):
            st.session_state.pending_lead = None

            st.session_state.messages.append({
                "role": "assistant",
                "content": "Okay, I won't save this lead."
            })

            st.rerun()

# --------------------------------------------------
# UPDATE LEAD CONFIRMATION
# --------------------------------------------------

if st.session_state.pending_update:

    st.divider()
    st.subheader("✏️ Confirm lead update")

    update = st.session_state.pending_update
    lead_id = update.get("lead_id")

    existing_lead = find_lead(lead_id)

    if existing_lead is None:
        st.error(f"No lead found with ID {lead_id}.")

        if st.button("Dismiss", key="dismiss_update"):
            st.session_state.pending_update = None
            st.rerun()

    else:
        st.write(f"**Lead ID:** {lead_id}")
        st.write(f"**Current name:** {existing_lead['name']}")
        st.write(f"**Current company:** {existing_lead['company']}")

        st.markdown("**Proposed changes:**")

        update_fields = [
            "name", "company", "role",
            "budget", "timeline", "message"
        ]

        for field in update_fields:
            if field in update:
                st.write(
                    f"- **{field.capitalize()}:** "
                    f"{existing_lead.get(field)} → {update[field]}"
                )

        st.warning(
            "The database has not been updated yet. "
            "Review the changes before approving."
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "✅ Confirm Update",
                type="primary",
                use_container_width=True,
                key="confirm_update"
            ):

                try:
                    updates = {
                        key: value
                        for key, value in update.items()
                        if key != "lead_id"
                    }

                    with st.spinner("Updating lead..."):
                        result = update_lead_via_mcp(
                            lead_id,
                            updates,
                            user_approved=True
                        )

                    result_data = json.loads(result)

                    if not isinstance(result_data, dict):
                        raise ValueError(
                            "Invalid response received from MCP."
                        )

                    if result_data.get("success") is True:

                        message = (
                            "Lead updated successfully! "
                            + result_data.get(
                                "message",
                                "Changes saved."
                            )
                        )

                        st.session_state.pending_update = None

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": message
                        })

                        st.rerun()

                    else:
                        error_message = result_data.get(
                            "message",
                            "Lead could not be updated."
                        )
                        st.error(f"Update failed: {error_message}")

                except Exception as e:
                    st.error(f"Could not update lead: {str(e)}")


        with col2:
            if st.button(
                "❌ Cancel",
                use_container_width=True,
                key="cancel_update"
            ):
                st.session_state.pending_update = None

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Lead update cancelled. No changes were made."
                })

                st.rerun()


# --------------------------------------------------
# DELETE LEAD CONFIRMATION
# --------------------------------------------------

if st.session_state.pending_delete:

    st.divider()
    st.subheader("🗑️ Confirm lead deletion")

    deletion = st.session_state.pending_delete
    lead_id = deletion.get("lead_id")

    existing_lead = find_lead(lead_id)

    if existing_lead is None:
        st.error(f"No lead found with ID {lead_id}.")

        if st.button("Dismiss", key="dismiss_delete"):
            st.session_state.pending_delete = None
            st.rerun()

    else:
        st.write(f"**Lead ID:** {lead_id}")
        st.write(f"**Name:** {existing_lead['name']}")
        st.write(f"**Company:** {existing_lead['company']}")
        st.write(f"**Role:** {existing_lead['role']}")

        st.error(
            "This action permanently deletes this lead from "
            "the database. It cannot be undone through this application."
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "🗑️ Yes, Delete Lead",
                type="primary",
                use_container_width=True,
                key="confirm_delete"
            ):

                try:
                    with st.spinner("Deleting lead..."):
                        result = delete_lead_via_mcp(
                        lead_id,
                        user_approved=True
                    )

                    result_data = json.loads(result)

                    if not isinstance(result_data, dict):
                        raise ValueError(
                            "Invalid response received from MCP."
                        )

                    if result_data.get("success") is True:

                        message = (
                            "Lead deleted successfully! "
                            + result_data.get(
                                "message",
                                "Lead removed from the database."
                            )
                        )

                        st.session_state.pending_delete = None

                        st.session_state.messages.append({
                            "role": "assistant",
                            "content": message
                        })

                        st.rerun()

                    else:
                        error_message = result_data.get(
                            "message",
                            "Lead could not be deleted."
                        )
                        st.error(f"Delete failed: {error_message}")

                except Exception as e:
                    st.error(f"Could not delete lead: {str(e)}")

        with col2:
            if st.button(
                "❌ Cancel",
                use_container_width=True,
                key="cancel_delete"
            ):
                st.session_state.pending_delete = None

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": "Lead deletion cancelled. No records were deleted."
                })

                st.rerun()
