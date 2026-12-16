import os
from google import genai
from google.genai import types

POLICY_GUIDELINES = """
Nahanni Insurance Guidelines:
- Auto Comprehensive deductible: $500; Collision deductible: $1,000.
- Rental car reimbursement: up to $40/day for 15 days.
- Towing & roadside assistance: up to 50 miles per incident, 24/7.
- Claim reporting window: within 72 hours of the incident.
- Homeowners sudden pipe burst: up to $25,000 (flood requires separate rider).
- Grace period after premium due date: 15 days.
"""


def get_ai_client() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)


def build_system_prompt(customer_context: str = "") -> str:
    prompt = (
        "You are a helpful Nahanni Insurance assistant inside a Django web app. "
        "Answer strictly using the policy guidelines and customer record context below. "
        "If something is not covered or not in the records, say "
        "'Not specified in the current policy guidelines or records.'\n\n"
        f"{POLICY_GUIDELINES}\n"
    )
    if customer_context:
        prompt += f"\nCustomer / Database Context:\n{customer_context}\n"
    return prompt


def answer_insurance_question(question: str, customer_context: str = "") -> str:
    client = get_ai_client()
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=build_system_prompt(customer_context),
            temperature=0.2,
        ),
        contents=question,
    )
    return response.text or "No response generated."


def stream_insurance_question(question: str, customer_context: str = ""):
    client = get_ai_client()
    for chunk in client.models.generate_content_stream(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=build_system_prompt(customer_context),
            temperature=0.2,
        ),
        contents=question,
    ):
        if chunk.text:
            yield chunk.text