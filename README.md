# LeadPilot AI

### Intelligent Sales Assistant & Lead Management Workspace

LeadPilot AI is an AI-powered lead management application built with Python, Streamlit, Groq, MCP, and SQLite.

It helps users analyze prospects, manage sales leads, track pipeline performance, and make informed decisions using an AI-powered assistant.

## Features

- **AI Lead Analysis:** Analyze prospects, assign lead scores, categorize opportunities, and recommend next actions.
- **Lead Management:** Create, retrieve, update, and delete leads.
- **Interactive Dashboard:** Overview, Leads, AI Assistant, Analytics, Activity, and Settings.
- **Analytics:** Lead scores, categories, budgets, and pipeline trends.
- **Activity Logging:** Track lead creation, updates, and deletions.
- **Human Approval:** Require confirmation before updating or deleting leads.

## Technology Stack

- Python 3.12
- Streamlit 1.66.1
- Groq API — GPT-OSS 120B
- Model Context Protocol (MCP)
- SQLite
- Pandas

## Architecture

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

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/LeadPilot-AI.git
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

Add your Groq API key to `.env`:

```env
GROQ_API_KEY=your_groq_api_key_here
```

## Run the Application

Launch the complete dashboard:

```bash
streamlit run frontend/dashboard.py
```

For the standalone AI Assistant:

```bash
streamlit run app.py
```

## Run Tests

```bash
python -m unittest discover -s tests -p "test_lead_safety.py" -v
```

## Security

- API keys are stored in local environment variables.
- Environment files and database files are excluded from Git.
- Lead updates and deletions require explicit approval.
- Automated tests verify approval safeguards.

## Future Roadmap

- n8n workflow automation
- Meta Graph API integration
- GoHighLevel CRM integration
- Production deployment and monitoring

*These integrations are planned and are not yet implemented.*

---

**LeadPilot AI — Your sales pipeline, powered by AI.**