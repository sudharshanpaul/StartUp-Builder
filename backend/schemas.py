from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ClarifiedIdea(BaseModel):
    product_name: str = Field(description="Name of the startup product")
    description: str = Field(description="Clear explanation of the startup")
    target_users: List[str] = Field(description="Primary customer segments")
    platform: str = Field(description="Main platform")
    revenue_model: str = Field(description="How the startup generates revenue")


class MarketAnalysis(BaseModel):
    market_size: str
    growth_rate: str
    target_market: str
    key_trends: List[str]


class CompetitorAnalysis(BaseModel):
    competitors: List[str]
    competitor_summary: Dict[str, str]
    feature_comparison: Dict[str, List[str]]


class ProductStrategy(BaseModel):
    core_features: List[str]
    differentiating_features: List[str]
    mvp_features: List[str]
    product_roadmap: List[str]


class BusinessModel(BaseModel):
    revenue_streams: List[str]
    pricing_strategy: str
    target_customers: List[str]
    customer_acquisition: List[str]
    cost_structure: List[str]


class FinancialPlan(BaseModel):
    startup_costs: Dict[str, float]
    monthly_operating_cost: float
    revenue_projection: Dict[str, float]
    break_even_month: int
    funding_required: float


class PitchDeck(BaseModel):
    slides: Dict[str, str]


class CriticFeedback(BaseModel):
    decision: Literal["APPROVE", "PIVOT", "REJECT"]
    feedback: str


class StartupState(BaseModel):
    idea: str
    clarified_idea: Optional[ClarifiedIdea] = None
    market_analysis: Optional[MarketAnalysis] = None
    competitor_analysis: Optional[CompetitorAnalysis] = None
    product_plan: Optional[ProductStrategy] = None
    business_model: Optional[BusinessModel] = None
    financials: Optional[FinancialPlan] = None
    pitch_deck: Optional[PitchDeck] = None
    iteration_count: int = 0
    critic_feedback: Optional[CriticFeedback] = None
    final_report: Optional[str] = None


class AnalyzeRequest(BaseModel):
    idea: str


class AnalyzeResult(BaseModel):
    report_markdown: str
    final_state: Dict[str, object]


class WorkflowNode(BaseModel):
    id: str
    label: str
    phase: str


class WorkflowEdge(BaseModel):
    source: str
    target: str
    kind: Literal["default", "retry", "report"] = "default"


class WorkflowGraphResponse(BaseModel):
    nodes: List[WorkflowNode]
    edges: List[WorkflowEdge]
