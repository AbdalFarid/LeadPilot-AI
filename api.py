
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT.parent / ".env")

from agent.lead_analyzer import analyze_lead
from database.db_manager import (
    initialize_database,
    save_lead,
    check_email_sent,
    get_email_status,
    mark_email_sent
)
from typing import Literal
initialize_database()
app = FastAPI(
    title="LeadPilot AI API",
    description="API bridge between n8n and LeadPilot AI",
    version="1.0.0"
)


class LeadRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    company: str = Field(default="Unknown", max_length=200)
    role: str = Field(default="Unknown", max_length=200)
    budget: str = Field(default="Unknown", max_length=100)
    timeline: str = Field(default="Unknown", max_length=100)
    message: str = Field(default="", max_length=2000)

class EmailStatusRequest(BaseModel):
    lead_id: int = Field(..., gt=0)
    category: Literal["HOT", "WARM", "COLD"]

def verify_api_key(api_key: str | None):
    expected_key = os.getenv("LEADPILOT_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="API key is not configured."
        )

    if not api_key or not secrets.compare_digest(api_key, expected_key):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )


@app.get("/")
def home():
    return {
        "success": True,
        "message": "LeadPilot AI API is running."
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/analyze")
def analyze_new_lead(
    lead: LeadRequest,
    x_api_key: str | None = Header(default=None)
):
    verify_api_key(x_api_key)

    try:
        lead_data = lead.model_dump()

        if not lead_data["name"].strip():
            raise HTTPException(
                status_code=422,
                detail="Lead name cannot be empty."
            )

        analysis = analyze_lead(lead_data)

        lead_id = save_lead(lead_data, analysis)

        return {
            "success": True,
            "lead_id": lead_id,
            "lead": lead_data,
            "analysis": analysis.model_dump()
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Lead processing failed. Check the API server logs."
        )

@app.post("/api/email/check")
def check_email_status(
    request: EmailStatusRequest,
    x_api_key: str | None = Header(default=None)
):
    verify_api_key(x_api_key)

    status = get_email_status(request.lead_id, request.category)

    return {
        "success": True,
        "lead_id": request.lead_id,
        "category": request.category,
        "already_sent": status == "sent",
        "status": status
    }


@app.post("/api/email/mark-sent")
def mark_email_as_sent(
    request: EmailStatusRequest,
    x_api_key: str | None = Header(default=None)
):
    verify_api_key(x_api_key)

    mark_email_sent(request.lead_id, request.category)

    return {
        "success": True,
        "lead_id": request.lead_id,
        "category": request.category,
        "status": "sent",
        "message": "Email delivery recorded successfully."
    }