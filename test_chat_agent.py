
from agent.chat_agent import generate_chat_response

sample_leads = [
    {
        "id": 2,
        "name": "Ahmed Khan",
        "company": "TechVision",
        "role": "Marketing Manager",
        "budget": "$5,000/month",
        "timeline": "Within 1 month",
        "message": "We need an AI lead generation system for our business.",
        "score": 82,
        "category": "HOT",
        "reasoning": "Strong budget and clear business requirement.",
        "next_action": "Book a discovery call."
    }
]

answer = generate_chat_response(
    "Tell me about Ahmed Khan.",
    sample_leads
)

print("\nLeadPilot AI Response:\n")
print(answer)
