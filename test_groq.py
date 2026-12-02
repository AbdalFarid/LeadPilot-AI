import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

# Debug line — remove later
print("API key loaded:", "YES" if api_key else "NO")
print("Key starts with:", api_key[:10] if api_key else "N/A")

if not api_key:
    print("ERROR: Groq API key not found.")
else:
    try:
        client = Groq(api_key=api_key)
        models = client.models.list()
        print("SUCCESS: Groq API connected!")
        for model in models.data[:5]:
            print("-", model.id)
    except Exception as e:
        print("Connection failed:", e)