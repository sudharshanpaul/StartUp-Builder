from __future__ import annotations

import json
import os
from typing import Dict, Iterator, List, Literal, TypedDict

from dotenv import load_dotenv
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from .schemas import (
    BusinessModel,
    ClarifiedIdea,
    CompetitorAnalysis,
    CriticFeedback,
    FinancialPlan,
    MarketAnalysis,
    PitchDeck,
    ProductStrategy,
    WorkflowEdge,
    WorkflowGraphResponse,
    WorkflowNode,
)

load_dotenv()
MAX_ITER = 2


class SearchQueries(BaseModel):
    queries: List[str]


class CompetitorQueries(BaseModel):
    queries: List[str]


class CompetitorList(BaseModel):
    competitors: List[str]


class MarketState(TypedDict):
    clarified_idea: ClarifiedIdea
    search_queries: List[str]
    search_results: List[str]
    market_analysis: MarketAnalysis


class CompetitorState(TypedDict):
    clarified_idea: ClarifiedIdea
    market_analysis: MarketAnalysis
    competitor_queries: List[str]
    competitor_search_results: List[str]
    competitors: List[str]
    competitor_research: List[str]
    competitor_analysis: CompetitorAnalysis


class StartupStateDict(TypedDict, total=False):
    idea: str
    clarified_idea: ClarifiedIdea
    market_analysis: MarketAnalysis
    competitor_analysis: CompetitorAnalysis
    product_plan: ProductStrategy
    business_model: BusinessModel
    financials: FinancialPlan
    pitch_deck: PitchDeck
    iteration_count: int
    critic_feedback: CriticFeedback
    final_report: str


WORKFLOW_NODES: List[WorkflowNode] = [
    WorkflowNode(id="clarify_idea", label="Clarify Idea", phase="core"),
    WorkflowNode(id="market.generate_queries", label="Market: Generate Queries", phase="market"),
    WorkflowNode(id="market.tavily_search", label="Market: Tavily Search", phase="market"),
    WorkflowNode(id="market.summarize_market", label="Market: Summarize", phase="market"),
    WorkflowNode(
        id="competitor.generate_competitor_queries",
        label="Competitor: Generate Queries",
        phase="competitor",
    ),
    WorkflowNode(
        id="competitor.search_competitors",
        label="Competitor: Search",
        phase="competitor",
    ),
    WorkflowNode(
        id="competitor.extract_competitors",
        label="Competitor: Extract",
        phase="competitor",
    ),
    WorkflowNode(
        id="competitor.research_competitors",
        label="Competitor: Deep Research",
        phase="competitor",
    ),
    WorkflowNode(
        id="competitor.analyze_competitors",
        label="Competitor: Analyze",
        phase="competitor",
    ),
    WorkflowNode(id="build_product_strategy", label="Build Product Strategy", phase="planning"),
    WorkflowNode(id="build_business_model", label="Build Business Model", phase="planning"),
    WorkflowNode(id="build_financial_plan", label="Build Financial Plan", phase="planning"),
    WorkflowNode(id="build_pitch_deck", label="Build Pitch Deck", phase="investor"),
    WorkflowNode(id="critic", label="Critic Review", phase="investor"),
    WorkflowNode(id="final_report", label="Final Report", phase="core"),
]


WORKFLOW_EDGES: List[WorkflowEdge] = [
    WorkflowEdge(source="clarify_idea", target="market.generate_queries"),
    WorkflowEdge(source="market.generate_queries", target="market.tavily_search"),
    WorkflowEdge(source="market.tavily_search", target="market.summarize_market"),
    WorkflowEdge(source="market.summarize_market", target="competitor.generate_competitor_queries"),
    WorkflowEdge(source="competitor.generate_competitor_queries", target="competitor.search_competitors"),
    WorkflowEdge(source="competitor.search_competitors", target="competitor.extract_competitors"),
    WorkflowEdge(source="competitor.extract_competitors", target="competitor.research_competitors"),
    WorkflowEdge(source="competitor.research_competitors", target="competitor.analyze_competitors"),
    WorkflowEdge(source="competitor.analyze_competitors", target="build_product_strategy"),
    WorkflowEdge(source="build_product_strategy", target="build_business_model"),
    WorkflowEdge(source="build_business_model", target="build_financial_plan"),
    WorkflowEdge(source="build_financial_plan", target="build_pitch_deck"),
    WorkflowEdge(source="build_pitch_deck", target="critic"),
    WorkflowEdge(source="critic", target="clarify_idea", kind="retry"),
    WorkflowEdge(source="critic", target="final_report", kind="report"),
]


def get_workflow_graph() -> WorkflowGraphResponse:
    return WorkflowGraphResponse(nodes=WORKFLOW_NODES, edges=WORKFLOW_EDGES)


def serialize(value: object) -> object:
    if isinstance(value, BaseModel):
        return value.model_dump()
    if isinstance(value, dict):
        return {k: serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize(v) for v in value]
    return value


def _assert_required_keys() -> None:
    required = ["GOOGLE_API_KEY", "GROQ_API_KEY", "TAVILY_API_KEY"]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise RuntimeError(
            "Missing API keys in environment: " + ", ".join(missing)
        )


def clarify_idea(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    llm_with_structured_output = llm.with_structured_output(ClarifiedIdea)

    prompt = f"""
        You are an expert startup strategist.
        Transform the following vague startup idea into a structured startup concept.
        Startup idea:
        {state['idea']}

        Ensure the concept is practical and realistic.
        """

    response = llm_with_structured_output.invoke(prompt)
    return {"clarified_idea": response}


def generate_search_queries(state: MarketState) -> Dict[str, object]:
    llm = ChatGroq(model="llama-3.3-70b-versatile")
    structured_llm = llm.with_structured_output(SearchQueries)

    prompt = f"""
    You are a startup market researcher.

    Based on the following startup concept, generate 2 web search queries
    to research the market size, growth, trends, and target customers.

    Startup Concept:
    {state['clarified_idea']}
    """

    response = structured_llm.invoke(prompt)
    return {"search_queries": response.queries}


def tavily_search(state: MarketState) -> Dict[str, object]:
    tool = TavilySearchResults(max_results=2)
    queries = state["search_queries"]
    results: List[str] = []

    for q in queries:
        response = tool.invoke({"query": q})
        results.extend([r["content"] for r in response])

    return {"search_results": results}


def summarize_market(state: MarketState) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(MarketAnalysis)

    results = "\n".join(state["search_results"])

    prompt = f"""
    You are a startup market analyst.

    Using the following research data, produce a structured
    market analysis.

    Research Data:
    {results}
    """

    response = structured_llm.invoke(prompt)
    return {"market_analysis": response}


def generate_competitor_queries(state: CompetitorState) -> Dict[str, object]:
    llm = ChatGroq(model="llama-3.3-70b-versatile")
    structured_llm = llm.with_structured_output(CompetitorQueries)

    prompt = f"""
    You are a startup analyst.

    Based on the following startup concept and market analysis,
    generate 2 search queries to find competing products or companies.

    Startup Concept:
    {state['clarified_idea']}

    Market Analysis:
    {state['market_analysis']}
    """

    response = structured_llm.invoke(prompt)
    return {"competitor_queries": response.queries}


def search_competitors(state: CompetitorState) -> Dict[str, object]:
    tool = TavilySearchResults(max_results=3)
    queries = state["competitor_queries"]
    results: List[str] = []

    for q in queries:
        response = tool.invoke({"query": q})
        results.extend([f"{r['title']} : {r['content']}" for r in response])

    return {"competitor_search_results": results}


def extract_competitors(state: CompetitorState) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite")
    structured_llm = llm.with_structured_output(CompetitorList)

    search_data = "\n".join(state["competitor_search_results"])

    prompt = f"""
    From the following research data, identify the main competing
    products or companies.

    Return 5 competitors, if 5 are not found then return as many as you find, but don't make any guesses.

    Research Data:
    {search_data}
    """

    response = structured_llm.invoke(prompt)
    return {"competitors": response.competitors}


def research_competitors(state: CompetitorState) -> Dict[str, object]:
    tool = TavilySearchResults(max_results=3)
    competitors = state["competitors"]
    results: List[str] = []

    for c in competitors:
        query = f"{c} product features business model"
        response = tool.invoke({"query": query})
        results.extend([f"{c} : {r['content']}" for r in response])

    return {"competitor_research": results}


def analyze_competitors(state: CompetitorState) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", temperature=0)
    structured_llm = llm.with_structured_output(CompetitorAnalysis)

    research_data = "\n".join(state["competitor_research"])

    prompt = f"""
    You are a startup strategy analyst.

    Using the research data below, analyze the competitors.

    Research Data:
    {research_data}

    Create:

    1. competitor_summary:
       short description of each competitor

    2. feature_comparison:
       key features of each competitor
    """

    response = structured_llm.invoke(prompt)
    return {"competitor_analysis": response}


def build_product_strategy(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(ProductStrategy)

    prompt = f"""
        You are a startup product strategist.

        Using the startup idea, market analysis, and competitor research,
        design a strong product strategy.

        Startup Idea:
        {state['clarified_idea']}

        Market Analysis:
        {state['market_analysis']}

        Competitor Analysis:
        {state['competitor_analysis']}

        Create a product strategy with the following sections:

        1. Core Features
        - Essential capabilities the product must include.

        2. Differentiating Features
        - Unique capabilities that competitors do not offer.

        3. MVP Features
        - The smallest set of features needed to launch the first version.

        4. Product Roadmap
        - Future improvements and expansions after MVP launch.

        Focus on practical startup execution.
    """

    response = structured_llm.invoke(prompt)
    return {"product_plan": response}


def build_business_model(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(BusinessModel)

    prompt = f"""
You are a startup business strategist.

Using the startup idea, market research, competitor analysis,
and product strategy, design a strong business model.

Startup Idea:
{state['clarified_idea']}

Market Analysis:
{state['market_analysis']}

Competitor Analysis:
{state['competitor_analysis']}

Product Strategy:
{state['product_plan']}

Create a business model including:

1. Revenue Streams
   - How the startup will generate income

2. Pricing Strategy
   - How the product should be priced

3. Target Customers
   - The primary customer segments

4. Customer Acquisition
   - Strategies to attract users

5. Cost Structure
   - Major costs involved in running the startup
"""

    response = structured_llm.invoke(prompt)
    return {"business_model": response}


def build_financial_plan(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(FinancialPlan)

    prompt = f"""
        You are a startup financial analyst.

        Using the startup idea, product plan, and business model,
        estimate the financial plan for launching this startup.

        Startup Idea:
        {state['clarified_idea']}

        Product Plan:
        {state['product_plan']}

        Business Model:
        {state['business_model']}

        Create a realistic financial plan including:

        1. Startup Costs
        - development
        - marketing
        - legal
        - infrastructure

        2. Monthly Operating Cost

        3. Revenue Projection
        - estimated revenue at early, mid, and mature stages

        4. Break-even Month
        - when the startup becomes profitable

        5. Funding Required
        - capital needed before profitability

        Assume realistic startup costs for a tech startup.
        """

    response = structured_llm.invoke(prompt)
    return {"financials": response}


def build_pitch_deck(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(PitchDeck)

    prompt = f"""
        You are an expert startup pitch consultant.

        Using the startup analysis below, create an investor pitch deck.

        Startup Idea:
        {state['clarified_idea']}

        Market Analysis:
        {state['market_analysis']}

        Competitor Analysis:
        {state['competitor_analysis']}

        Product Plan:
        {state['product_plan']}

        Business Model:
        {state['business_model']}

        Financial Plan:
        {state['financials']}

        Create a pitch deck with these slides:

        1. Startup Overview
        2. Problem
        3. Solution
        4. Market Opportunity
        5. Product
        6. Business Model
        7. Competition
        8. Financials
        9. Funding Ask

        Each slide should contain concise investor-friendly text.
    """

    response = structured_llm.invoke(prompt)
    return {"pitch_deck": response}


def critic_agent(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")
    structured_llm = llm.with_structured_output(CriticFeedback)

    prompt = f"""
You are a venture capitalist evaluating a startup opportunity.

Evaluate the following startup package carefully.

Startup Idea:
{state['clarified_idea']}

Market Analysis:
{state['market_analysis']}

Competitor Analysis:
{state['competitor_analysis']}

Product Plan:
{state['product_plan']}

Business Model:
{state['business_model']}

Financial Plan:
{state['financials']}

Pitch Deck:
{state['pitch_deck']}

Your task:

Decide whether this startup should be:

APPROVE -> strong startup opportunity
PIVOT -> idea needs improvement
REJECT -> weak or unrealistic startup

Provide a clear explanation.

Return structured output with:
decision
feedback
"""

    response = structured_llm.invoke(prompt)

    current_iter = state.get("iteration_count", 0)
    if response.decision != "APPROVE":
        current_iter += 1

    return {
        "critic_feedback": response,
        "iteration_count": current_iter,
    }


def build_final_report(state: StartupStateDict) -> Dict[str, object]:
    llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash")

    prompt = f"""
        You are an expert startup analyst.

        Create a comprehensive startup report based on the information below.

        Startup Idea:
        {state['clarified_idea']}

        Market Analysis:
        {state['market_analysis']}

        Competitor Analysis:
        {state['competitor_analysis']}

        Product Plan:
        {state['product_plan']}

        Business Model:
        {state['business_model']}

        Financial Plan:
        {state['financials']}

        Pitch Deck:
        {state['pitch_deck']}

        Critic Evaluation:
        Decision: {state['critic_feedback'].decision}
        Feedback: {state['critic_feedback'].feedback}

        Write a clean structured report containing:

        1. Startup Overview
        2. Market Opportunity
        3. Competitor Landscape
        4. Product Strategy
        5. Business Model
        6. Financial Plan
        7. Investor Pitch Summary
        8. Critic Evaluation
        9. Final Recommendation

        Make the report professional and concise.
        """

    response = llm.invoke(prompt)
    return {"final_report": response.content}


def _sse_message(payload: Dict[str, object]) -> str:
    return f"data: {json.dumps(payload, default=str)}\n\n"


def stream_workflow_events(idea: str) -> Iterator[str]:
    try:
        _assert_required_keys()
    except Exception as exc:
        yield _sse_message(
            {
                "type": "workflow_failed",
                "error": str(exc),
            }
        )
        return

    state: StartupStateDict = {"idea": idea, "iteration_count": 0}

    yield _sse_message(
        {
            "type": "workflow_started",
            "graph": serialize(get_workflow_graph()),
            "idea": idea,
        }
    )

    try:
        done = False
        while not done:
            yield _sse_message({"type": "node_started", "node": "clarify_idea"})
            clarify_out = clarify_idea(state)
            state.update(clarify_out)
            yield _sse_message({"type": "node_completed", "node": "clarify_idea", "output": serialize(clarify_out)})

            market_state: MarketState = {
                "clarified_idea": state["clarified_idea"],
                "search_queries": [],
                "search_results": [],
                "market_analysis": state.get("market_analysis") if "market_analysis" in state else MarketAnalysis(
                    market_size="",
                    growth_rate="",
                    target_market="",
                    key_trends=[],
                ),
            }

            yield _sse_message({"type": "node_started", "node": "market.generate_queries"})
            market_queries = generate_search_queries(market_state)
            market_state.update(market_queries)
            yield _sse_message({"type": "node_completed", "node": "market.generate_queries", "output": serialize(market_queries)})

            yield _sse_message({"type": "node_started", "node": "market.tavily_search"})
            market_search = tavily_search(market_state)
            market_state.update(market_search)
            yield _sse_message({"type": "node_completed", "node": "market.tavily_search", "output": serialize(market_search)})

            yield _sse_message({"type": "node_started", "node": "market.summarize_market"})
            market_summary = summarize_market(market_state)
            market_state.update(market_summary)
            state.update(market_summary)
            yield _sse_message({"type": "node_completed", "node": "market.summarize_market", "output": serialize(market_summary)})

            competitor_state: CompetitorState = {
                "clarified_idea": state["clarified_idea"],
                "market_analysis": state["market_analysis"],
                "competitor_queries": [],
                "competitor_search_results": [],
                "competitors": [],
                "competitor_research": [],
                "competitor_analysis": state.get("competitor_analysis") if "competitor_analysis" in state else CompetitorAnalysis(
                    competitors=[],
                    competitor_summary={},
                    feature_comparison={},
                ),
            }

            yield _sse_message({"type": "node_started", "node": "competitor.generate_competitor_queries"})
            comp_queries = generate_competitor_queries(competitor_state)
            competitor_state.update(comp_queries)
            yield _sse_message({"type": "node_completed", "node": "competitor.generate_competitor_queries", "output": serialize(comp_queries)})

            yield _sse_message({"type": "node_started", "node": "competitor.search_competitors"})
            comp_search = search_competitors(competitor_state)
            competitor_state.update(comp_search)
            yield _sse_message({"type": "node_completed", "node": "competitor.search_competitors", "output": serialize(comp_search)})

            yield _sse_message({"type": "node_started", "node": "competitor.extract_competitors"})
            comp_extract = extract_competitors(competitor_state)
            competitor_state.update(comp_extract)
            yield _sse_message({"type": "node_completed", "node": "competitor.extract_competitors", "output": serialize(comp_extract)})

            yield _sse_message({"type": "node_started", "node": "competitor.research_competitors"})
            comp_research = research_competitors(competitor_state)
            competitor_state.update(comp_research)
            yield _sse_message({"type": "node_completed", "node": "competitor.research_competitors", "output": serialize(comp_research)})

            yield _sse_message({"type": "node_started", "node": "competitor.analyze_competitors"})
            comp_analysis = analyze_competitors(competitor_state)
            competitor_state.update(comp_analysis)
            state.update(comp_analysis)
            yield _sse_message({"type": "node_completed", "node": "competitor.analyze_competitors", "output": serialize(comp_analysis)})

            yield _sse_message({"type": "node_started", "node": "build_product_strategy"})
            prod_out = build_product_strategy(state)
            state.update(prod_out)
            yield _sse_message({"type": "node_completed", "node": "build_product_strategy", "output": serialize(prod_out)})

            yield _sse_message({"type": "node_started", "node": "build_business_model"})
            biz_out = build_business_model(state)
            state.update(biz_out)
            yield _sse_message({"type": "node_completed", "node": "build_business_model", "output": serialize(biz_out)})

            yield _sse_message({"type": "node_started", "node": "build_financial_plan"})
            fin_out = build_financial_plan(state)
            state.update(fin_out)
            yield _sse_message({"type": "node_completed", "node": "build_financial_plan", "output": serialize(fin_out)})

            yield _sse_message({"type": "node_started", "node": "build_pitch_deck"})
            deck_out = build_pitch_deck(state)
            state.update(deck_out)
            yield _sse_message({"type": "node_completed", "node": "build_pitch_deck", "output": serialize(deck_out)})

            yield _sse_message({"type": "node_started", "node": "critic"})
            critic_out = critic_agent(state)
            state.update(critic_out)
            yield _sse_message({"type": "node_completed", "node": "critic", "output": serialize(critic_out)})

            decision = state["critic_feedback"].decision
            if decision == "APPROVE" or state["iteration_count"] >= MAX_ITER:
                yield _sse_message({"type": "node_started", "node": "final_report"})
                final_out = build_final_report(state)
                state.update(final_out)
                yield _sse_message({"type": "node_completed", "node": "final_report", "output": serialize(final_out)})
                done = True
            else:
                yield _sse_message(
                    {
                        "type": "workflow_retry",
                        "next_node": "clarify_idea",
                        "iteration_count": state["iteration_count"],
                        "reason": state["critic_feedback"].feedback,
                    }
                )

        yield _sse_message(
            {
                "type": "workflow_completed",
                "report_markdown": state.get("final_report", ""),
                "final_state": serialize(state),
            }
        )

    except Exception as exc:
        yield _sse_message(
            {
                "type": "workflow_failed",
                "error": str(exc),
            }
        )


def run_workflow_once(idea: str) -> Dict[str, object]:
    report = ""
    final_state: Dict[str, object] = {}

    for event in stream_workflow_events(idea):
        payload = json.loads(event.replace("data: ", "", 1))
        if payload.get("type") == "workflow_completed":
            report = str(payload.get("report_markdown", ""))
            final_state = payload.get("final_state", {})
        if payload.get("type") == "workflow_failed":
            raise RuntimeError(str(payload.get("error", "Workflow failed")))

    return {
        "report_markdown": report,
        "final_state": final_state,
    }
