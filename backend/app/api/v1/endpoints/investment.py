from fastapi import APIRouter, HTTPException

from app.schemas.investment import InvestmentRequest
from app.services.investment_ai_service import AIUnavailable, generate_ai_recommendation

router = APIRouter(tags=["Investment"])


@router.post("/ai-recommend")
def ai_recommend(data: InvestmentRequest):
    try:
        recommendation = generate_ai_recommendation(
            data.amount, data.duration, data.risk_level, data.goal
        )
    except AIUnavailable as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI provider error: {e}")
    return {"recommendation": recommendation}
