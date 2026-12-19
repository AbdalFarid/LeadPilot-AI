# LeadPilot AI

### Intelligent Sales Assistant & Lead Automation System

LeadPilot AI is an AI-powered lead management and automation system for small businesses, built with Python, Streamlit, FastAPI, Groq, MCP, SQLite, and n8n.

It captures leads (including from Facebook Meta Lead Ads), scores them with AI, categorizes them as HOT, WARM, or COLD, stores them in SQLite, and sends personalized follow-up emails through Gmail, without ever emailing the same lead twice.

## Features

- **AI Lead Analysis:** Score leads from 0 to 100 and recommend the next action.
  - HOT: 75-100
  - WARM: 40-74
  - COLD: 0-39
- **Lead Management (MCP tools):** Create, retrieve, analyze, update, and delete leads.
- **Interactive Dashboard:** Overview, Leads, AI Assistant, Analytics, Activity, and Settings.
- **Activity Logging:** Track lead creation, updates, and deletions.
- **Human Approval:** Confirmation required before saving, updating, or deleting leads.
- **Duplicate Detection:** Leads are matched by name and company. Duplicates return HTTP 409.
- **REST API (FastAPI):** Lead analysis and email-tracking endpoints.
- **n8n Automation:** Webhook-driven workflow that analyzes leads and emails them based on score.
- **Duplicate Email Prevention:** The workflow checks whether an email was already sent before sending another.
- **Dynamic Email Templates:** HOT, WARM, and COLD emails include the lead's name, company, role, budget, AI score, and recommended next action.
- **Failure Handling:** API errors are routed to an error handler; Gmail nodes retry up to 3 times.
- **Email Delivery Logging:** Every sent email is recorded through the API.
- **Meta Lead Ads Integration:** Receives Meta webhook notifications, fetches the full lead from the Graph API, and feeds it into the same workflow.

## Technology Stack

- Python 3.12
- Streamlit
- FastAPI + Uvicorn
- Groq API (GPT-OSS 120B)
- Model Context Protocol (MCP)
- SQLite
- n8n (self-hosted, Docker)
- Gmail OAuth2
- Meta Graph API (v27.0)
- Cloudflare Quick Tunnel (public HTTPS URL for local development)
- Pandas

## Architecture

### Application

```text
Streamlit Dashboard
        |
    AI Assistant
        |
    Groq AI Agent
        |
     MCP Client
        |
     MCP Server
        |
   Lead Management Tools
        |
   SQLite Database
        |
    Activity Log
```

### Automation Workflow (n8n)

```text
Webhook (direct lead)        Meta Lead Ads POST Webhook
        |                              |
   Edit Fields                  HTTP Request (Graph API: fetch lead)
        |                              |
        |                      Map Meta Fields
        |                              |
        +--------------+---------------+
                       |
        HTTP Request -> FastAPI /api/analyze
                       |
              Check API Response
              |                 |
        (success)          (error) -> API Error Handler -> Stop and Error
              |
        If Duplicate Lead (HTTP 409 handled separately)
              |
        HOT / WARM / COLD routing
              |
        Check email already sent (FastAPI /api/email/check)
              |
        Send Gmail message (retry x3)
              |
        Mark email sent (FastAPI /api/email/mark-sent)
```

Meta webhook verification uses a separate GET webhook that checks the verify token and returns `hub.challenge`.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/analyze` | Analyze and save a lead (returns 409 on duplicates) |
| POST | `/api/email/check` | Check whether an email was already sent for a lead |
| POST | `/api/email/mark-sent` | Record that an email was sent |

## Installation

Clone the repository:

```bash
git clone https://github.com/AbdalFarid/LeadPilot-AI.git
cd LeadPilot-AI
```

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your environment file:

```bash
copy .env.example .env
```

Add your keys to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
LEADPILOT_API_KEY=choose_a_long_random_secret
```

`LEADPILOT_API_KEY` protects the FastAPI endpoints. n8n sends it in the `X-API-Key` header.

## Run the Application

Launch the complete dashboard:

```bash
streamlit run frontend/dashboard.py
```

For the standalone AI Assistant:

```bash
streamlit run app.py
```

## Run the Automation Stack

1. **Start the FastAPI backend:**

   ```bash
   python -m uvicorn api:app --host 0.0.0.0 --port 8000
   ```

   Verify it with `http://localhost:8000/health`.

2. **Start n8n (Docker)** and open `http://localhost:5678`. n8n reaches the backend at `http://host.docker.internal:8000`.

3. **Configure credentials in n8n:**
   - Gmail OAuth2 account
   - Header Auth credential for the Meta Page Access Token (`Authorization: Bearer <token>`)

4. **For Meta Lead Ads, expose n8n publicly** with a Cloudflare Quick Tunnel:

   ```bash
   docker run --rm cloudflare/cloudflared:latest tunnel --url http://host.docker.internal:5678
   ```

   Set the Meta app's webhook Callback URL to:

   ```text
   https://<your-tunnel-hostname>/webhook/meta-lead-webhook
   ```

   The workflow must be **published** for the production webhook URL to work.

## Import the n8n Workflow

The exported workflow is in [`n8n/workflow.json`](n8n/workflow.json). Secrets are replaced with placeholders.

1. In n8n, choose **Import from File** and select `n8n/workflow.json`.
2. Replace `YOUR_LEADPILOT_API_KEY` in the HTTP Request nodes with your `LEADPILOT_API_KEY`.
3. Replace `YOUR_META_VERIFY_TOKEN` in the `If2` node with the verify token you set in the Meta app.
4. Reconnect your Gmail OAuth2 credential and create the Meta Page token Header Auth credential.
5. Change the Gmail recipient and the email in `Map Meta Fields` to your own address while testing.
6. Publish the workflow.

## Screenshots

### Complete workflow

![Complete n8n workflow](n8n/Complete%20n8n%20workflow.PNG)

### Lead analysis and email branches

![n8n lead analysis and email branches](n8n/n8n%201.PNG)

### Meta Lead Ads flow

![n8n Meta Lead Ads flow](n8n/n8n%202.PNG)

## Run Tests

```bash
python -m unittest discover -s tests -p "test_lead_safety.py" -v
```

## Security

- API keys and tokens are stored in environment variables or n8n credentials, never in the repository.
- Environment files and database files are excluded from Git.
- Lead updates and deletions require explicit approval.
- Automated tests verify the approval and duplicate-detection safeguards.
- Meta webhook verification checks a secret verify token and rejects mismatches with HTTP 403.

## Testing Status

| Area | Status |
|---|---|
| Lead safety tests (4) | Passing |
| Duplicate email prevention | Tested |
| HOT / WARM / COLD email branches and delivery logging | Tested |
| Meta webhook verification (GET) | Tested |
| Meta POST event received by n8n | Tested using Meta's webhook **Test** button |
| Fetching a lead from the Graph API | Tested with a Meta test lead |
| Full flow: Meta event -> Graph API -> AI analysis -> Gmail -> delivery log | Tested end to end with a test lead |

## Known Limitations

These come from running the project locally in development mode:

- **Meta Lead Ads Testing Tool delivery:** While the Meta app is unpublished, the Testing Tool's real-time delivery status stayed "Pending" in my testing. The end-to-end flow was verified using Meta's webhook Test button and a test lead fetched from the Graph API, not an automatic Testing Tool delivery.
- **Meta Page Access Token expires** after a few hours when generated from Graph API Explorer. A long-lived token is needed for continuous operation.
- **Cloudflare Quick Tunnel URLs change** each time the tunnel restarts, so the Meta Callback URL must be updated.
- **Gmail OAuth tokens** can expire quickly while the Google OAuth app is in "Testing" mode (about 7 days) and may need reconnecting.
- **Meta test leads** contain dummy data, and the Meta form does not collect job title, budget, or timeline, so those fields use default values in the mapping step.
- In the demo configuration, the email recipient is set to the developer's own address so no real lead is emailed during testing. In production it would come from the Meta lead's `email` field.
- Everything runs locally (Docker, FastAPI, tunnel), so the system stops when the machine is turned off.

## Future Roadmap

- GoHighLevel CRM integration (not started)
- Long-lived Meta tokens and a permanent tunnel / hosted deployment
- Meta app review and publishing for live lead delivery
- Production deployment and monitoring

---

**LeadPilot AI — Your sales pipeline, powered by AI.**
