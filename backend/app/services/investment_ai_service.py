import json

from app.core.config import settings

PROMPT = """You are a professional financial advisor.

User details:
- Surplus amount: ₹{amount:,.0f}
- Investment duration: {duration}
- Risk appetite: {risk_level}
- Goal: {goal}

Respond with a JSON object with exactly these string keys:
"allocation" (percentage breakdown), "expected_return" (range),
"strategy_explanation", "risk_note", "disclaimer".
"""


class AIUnavailable(RuntimeError):
    pass


def generate_ai_recommendation(amount, duration, risk_level, goal) -> dict:
    if not settings.OPENAI_API_KEY:
        raise AIUnavailable("OPENAI_API_KEY is not configured")

    from openai import OpenAI  # imported lazily so the app starts without it

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        messages=[{
            "role": "user",
            "content": PROMPT.format(
                amount=amount,
                duration=duration.replace("_", " "),
                risk_level=risk_level,
                goal=goal.replace("_", " "),
            ),
        }],
        response_format={"type": "json_object"},
        temperature=0.4,
    )
    content = response.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return {"strategy_explanation": content}
