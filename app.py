
"""
LeadPilot AI
Main Streamlit Application Entry Point
"""

import runpy
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent

# Main frontend application
FRONTEND_APP = PROJECT_ROOT / "frontend" / "chat.py"


def main():
    """Launch the LeadPilot AI frontend."""

    if not FRONTEND_APP.exists():
        raise FileNotFoundError(
            f"Frontend application not found: {FRONTEND_APP}"
        )

    runpy.run_path(
        str(FRONTEND_APP),
        run_name="__main__"
    )


if __name__ == "__main__":
    main()
