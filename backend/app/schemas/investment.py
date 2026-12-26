from typing import Literal

from pydantic import BaseModel, Field


class InvestmentRequest(BaseModel):
    amount: float = Field(gt=0, description="Surplus amount in INR")
    duration: Literal["3_months", "6_months", "1_year", "3_years", "5_years"]
    risk_level: Literal["low", "medium", "high"]
    goal: Literal["capital_safety", "balanced_growth", "aggressive_growth"]
