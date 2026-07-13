import os
import asyncio
import json
import base64
import re
from typing import Any, AsyncIterator, TypedDict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph

load_dotenv()

app = FastAPI(title="System Design Architect Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DesignRequest(BaseModel):
    prompt: str
    context: str | None = None


class DesignStep(BaseModel):
    agent: str
    message: str
    status: str


class WorkflowState(TypedDict, total=False):
    prompt: str
    context: str
    architect_output: str
    reviewer_output: str
    final_design: str


def _build_llm() -> Any | None:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    from langchain_google_genai import ChatGoogleGenerativeAI

    for model_name in ("gemini-2.0-flash", "gemini-1.5-flash", "gemini-1.5-pro"):
        try:
            return ChatGoogleGenerativeAI(
                model=model_name,
                google_api_key=api_key,
                temperature=0.2,
                max_output_tokens=1800,
            )
        except Exception:
            continue

    return None


def _build_workflow() -> Any:
    llm = _build_llm()

    def call_llm(prompt_text: str, system_text: str) -> str:
        if llm is None:
            return f"Fallback response: {prompt_text}"

        try:
            response = llm.invoke(
                [
                    ("system", system_text),
                    ("human", prompt_text),
                ]
            )
            return str(response.content)
        except Exception:
            return (
                "Gemini call failed due to quota or connectivity issues. "
                "Using a deterministic fallback architecture response."
            )

    def architect_node(state: WorkflowState) -> dict[str, str]:
        prompt = state.get("prompt", "")
        context = state.get("context", "")
        prompt_text = (
            f"Create an architecture plan for: {prompt}. "
            f"Context: {context or 'No additional context provided.'}"
        )
        system_text = (
            "You are an expert principal software architect. "
            "Produce a concise architecture plan with services, data flow, and key concerns."
        )
        return {"architect_output": call_llm(prompt_text, system_text)}

    def reviewer_node(state: WorkflowState) -> dict[str, str]:
        architect_output = state.get("architect_output", "")
        prompt_text = f"Review this architecture plan:\n\n{architect_output}"
        system_text = (
            "You are a senior technical reviewer. Review the architecture for security, resilience, "
            "scalability, and cost tradeoffs."
        )
        return {"reviewer_output": call_llm(prompt_text, system_text)}

    def finalize_node(state: WorkflowState) -> dict[str, str]:
        final_design = (
            f"Architect output:\n{state.get('architect_output', '')}\n\n"
            f"Reviewer output:\n{state.get('reviewer_output', '')}"
        )
        return {"final_design": final_design}

    workflow = StateGraph(WorkflowState)
    workflow.add_node("architect", architect_node)
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("finalize", finalize_node)
    workflow.add_edge(START, "architect")
    workflow.add_edge("architect", "reviewer")
    workflow.add_edge("reviewer", "finalize")
    workflow.add_edge("finalize", END)
    return workflow.compile()


def _escape_svg_text(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _infer_components(prompt: str, summary: str) -> list[str]:
    prompt_lower = prompt.lower()
    summary_lower = summary.lower()

    if "saas" in prompt_lower or "tenant" in prompt_lower or "multi" in prompt_lower:
        components = [
            "Client",
            "API Gateway",
            "Auth Service",
            "Application Service",
            "Database",
            "Cache",
            "Queue",
            "Monitoring",
        ]
        if "billing" in prompt_lower or "billing" in summary_lower or "payment" in prompt_lower:
            components.insert(4, "Billing Service")
        if "analytics" in prompt_lower or "analytics" in summary_lower:
            components.insert(5, "Analytics Service")
        return components[:8]

    if "iot" in prompt_lower or "device" in prompt_lower:
        components = [
            "Edge Device",
            "Gateway",
            "Event Broker",
            "Analytics Engine",
            "Time Series DB",
            "Alerting",
            "Command API",
            "Ops Console",
        ]
        return components[:8]

    if "video" in prompt_lower or "stream" in prompt_lower or "media" in prompt_lower:
        components = [
            "Ingest",
            "Transcoder",
            "CDN",
            "Playback API",
            "Auth",
            "Metadata DB",
            "Queue",
            "Monitoring",
        ]
        return components[:8]

    components = [
        "Client",
        "Load Balancer",
        "API Service",
        "Worker Pool",
        "Cache",
        "Database",
        "Queue",
        "Observability",
    ]
    if "auth" in prompt_lower or "auth" in summary_lower:
        components.insert(2, "Identity Service")
    return components[:8]


def _build_diagram_svg(prompt: str, summary: str) -> str:
    cleaned_summary = re.sub(r"\s+", " ", summary).strip()[:280]
    prompt_lower = prompt.lower()

    if "saas" in prompt_lower or "tenant" in prompt_lower or "multi" in prompt_lower:
        title = "Multi-tenant SaaS"
        primary_color = "#38bdf8"
        secondary_color = "#34d399"
    elif "iot" in prompt_lower or "device" in prompt_lower:
        title = "IoT Edge Platform"
        primary_color = "#f59e0b"
        secondary_color = "#fb7185"
    elif "video" in prompt_lower or "stream" in prompt_lower or "media" in prompt_lower:
        title = "Streaming Media"
        primary_color = "#a78bfa"
        secondary_color = "#22d3ee"
    else:
        title = "Distributed Platform"
        primary_color = "#60a5fa"
        secondary_color = "#34d399"

    components = _infer_components(prompt, cleaned_summary)
    node_count = len(components)
    cols = 4 if node_count > 6 else 3 if node_count > 4 else 2
    rows = (node_count + cols - 1) // cols
    width = 150
    height = 92
    start_x = 70
    start_y = 90
    gap_x = 180 if cols > 2 else 220
    gap_y = 140

    nodes: list[tuple[int, int, int, int, str, str]] = []
    for idx, component in enumerate(components):
        col = idx % cols
        row = idx // cols
        x = start_x + col * gap_x
        y = start_y + row * gap_y
        stroke = primary_color if row == 0 else secondary_color
        nodes.append((x, y, width, height, component, stroke))

    node_markup = "".join(
        f"<rect class='node' x='{x}' y='{y}' width='{w}' height='{h}' rx='16' fill='#0f172a' stroke='{stroke}' stroke-width='2'/><text x='{x + w / 2}' y='{y + h / 2 + 8}' text-anchor='middle' fill='#f8fafc' font-size='16' font-family='Arial'>{_escape_svg_text(label)}</text>"
        for x, y, w, h, label, stroke in nodes
    )

    lines = []
    for idx in range(len(nodes) - 1):
        x1, y1, w1, h1, _, _ = nodes[idx]
        x2, y2, _, _, _, _ = nodes[idx + 1]
        lines.append(
            f"<line x1='{x1 + w1 / 2}' y1='{y1 + h1}' x2='{x2 + 75}' y2='{y2}' stroke='#64748b' stroke-width='2'/>"
        )

    summary_text = _escape_svg_text(cleaned_summary)
    service_count = min(8, 3 + len(re.findall(r"service|api|database|queue|cache|worker|ingest|analytics|gateway|broker|cdn|monitoring", cleaned_summary.lower())))

    return f"""
    <svg xmlns='http://www.w3.org/2000/svg' width='960' height='560'>
      <rect width='960' height='560' fill='#07111f'/>
      <text x='480' y='46' text-anchor='middle' fill='#f8fafc' font-size='28' font-family='Arial'>{title}</text>
      {node_markup}
      {''.join(lines)}
      <rect x='80' y='470' width='800' height='50' rx='12' fill='#111827' stroke='#64748b' stroke-width='1'/>
      <text x='480' y='503' text-anchor='middle' fill='#94a3b8' font-size='18' font-family='Arial'>{summary_text}</text>
      <text x='480' y='535' text-anchor='middle' fill='#60a5fa' font-size='15' font-family='Arial'>Services: {service_count}</text>
    </svg>
    """


async def run_agent_workflow(prompt: str, context: str | None) -> AsyncIterator[str]:
    workflow = _build_workflow()
    state: WorkflowState = {
        "prompt": prompt,
        "context": context or "",
        "architect_output": "",
        "reviewer_output": "",
        "final_design": "",
    }

    yield f"data: {json.dumps(DesignStep(agent='Architect', message='Preparing Gemini architect agent', status='in_progress').model_dump())}\n\n"

    for update in workflow.stream(state, stream_mode="updates"):
        if "architect" in update:
            payload = update["architect"]
            architect_output = payload.get("architect_output", "")
            if architect_output:
                yield f"data: {json.dumps(DesignStep(agent='Architect', message='Drafting services, data flows, and boundaries', status='in_progress').model_dump())}\n\n"
        elif "reviewer" in update:
            payload = update["reviewer"]
            reviewer_output = payload.get("reviewer_output", "")
            if reviewer_output:
                yield f"data: {json.dumps(DesignStep(agent='Reviewer', message='Validating resilience and security tradeoffs', status='in_progress').model_dump())}\n\n"
        elif "finalize" in update:
            final_design = update["finalize"].get("final_design", "")
            if final_design:
                svg = _build_diagram_svg(prompt, final_design)
                encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
                diagram = {
                    "type": "architecture-diagram",
                    "image": f"data:image/svg+xml;base64,{encoded}",
                }
                yield f"data: {json.dumps(diagram)}\n\n"
                yield f"data: {json.dumps(DesignStep(agent='Architect', message='Architecture diagram generated successfully', status='completed').model_dump())}\n\n"

        await asyncio.sleep(0.15)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/design")
async def design(req: DesignRequest):
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt is required")

    return {"status": "accepted", "message": "Workflow started"}


@app.post("/design/stream")
async def design_stream(req: DesignRequest):
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt is required")

    async def event_stream() -> AsyncIterator[str]:
        async for event in run_agent_workflow(req.prompt, req.context):
            yield event

    return StreamingResponse(event_stream(), media_type="text/event-stream")
