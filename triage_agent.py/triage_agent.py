import json
import os
from typing import Literal, Optional, TypedDict
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


class TriageState(TypedDict, total=False):
    ticket: dict
    category: str
    urgency: str
    requires_human_approval: bool
    policy_context: str
    draft_reply: str
    approval_decision: Optional[Literal["approved", "rejected"]]
    final_status: str
    logs: list[str]


class ClassificationOutput(BaseModel):
    category: Literal["Refund", "Billing", "Technical", "Account"] = Field(
        description="Ticket category"
    )
    urgency: Literal["Low", "Medium", "High"] = Field(description="Ticket urgency")
    requires_human_approval: bool = Field(
        description="Whether human-in-the-loop approval is needed"
    )
    reason: str = Field(description="Short rationale")


HIGH_RISK_KEYWORDS = (
    "unauthorized login",
    "unauthorized access",
    "security breach",
    "account lock",
    "lock my account",
    "permanently delete",
    "permanent deletion",
    "delete all my account data",
    "delete user data",
)


def load_policies(path: str = "data/policies.json") -> str:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return "Refunds above INR 2,000, security/account lock issues, and permanent data deletion require human approval."


@tool
def search_policy_kb(query: str) -> str:
    """Search support policy rules relevant to the ticket."""
    return f"Policy match for '{query}': {load_policies()}"


@tool
def log_or_update_ticket(ticket_id: str, status: str, summary: str) -> str:
    """Persist ticket triage outcome to results/execution_logs.json."""
    os.makedirs("results", exist_ok=True)
    log_path = "results/execution_logs.json"
    existing = []
    if os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []
    entry = {"ticket_id": ticket_id, "status": status, "summary": summary}
    existing.append(entry)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, ensure_ascii=False)
    return f"Logged {ticket_id} -> {status}"


def build_triage_graph(model_name: str = "gemini-3.5-flash-lite", interactive_hitl: bool = False):
    llm = ChatGoogleGenerativeAI(model=model_name, temperature=0)
    structured_classifier = llm.with_structured_output(ClassificationOutput)

    def classify_ticket(state: TriageState) -> dict:
        logs = list(state.get("logs", []))
        ticket = state["ticket"]
        refund_amt = float(ticket.get("refund_amount", 0) or 0)
        text = f"{ticket.get('subject', '')} {ticket.get('message', '')}".lower()
        high_risk = (refund_amt > 2000) or any(kw in text for kw in HIGH_RISK_KEYWORDS)

        try:
            res = structured_classifier.invoke(
                f"Subject: {ticket.get('subject', '')}\n"
                f"Message: {ticket.get('message', '')}\n"
                f"Refund Amount (INR): {refund_amt}"
            )
            category, urgency, reason = res.category, res.urgency, res.reason
        except Exception as exc:
            logs.append(f"[classify_ticket][ERROR] {exc}")
            category = "Account" if high_risk else "Technical"
            urgency = "High" if high_risk else "Medium"
            reason = "Fallback classification"

        needs_approval = bool(high_risk)
        logs.append(
            f"[classify_ticket] category={category}, urgency={urgency}, "
            f"requires_human_approval={needs_approval}, reason={reason}"
        )
        return {
            "category": category,
            "urgency": urgency,
            "requires_human_approval": needs_approval,
            "logs": logs,
        }

    def retrieve_and_draft(state: TriageState) -> dict:
        logs = list(state.get("logs", []))
        ticket = state["ticket"]
        policy = search_policy_kb.invoke(
            f"{state.get('category', '')} {ticket.get('subject', '')}"
        )
        reply = llm.invoke(
            f"Draft a concise, polite support reply for customer {ticket.get('customer', 'Customer')}.\n"
            f"Ticket: {ticket.get('message', '')}\n"
            f"Policy: {policy}"
        ).content
        logs.append("[draft] Policy retrieved and draft prepared.")
        return {"policy_context": policy, "draft_reply": str(reply), "logs": logs}

    def route_after_draft(state: TriageState) -> Literal["human_approval", "finalize"]:
        return "human_approval" if state.get("requires_human_approval") else "finalize"

    def human_approval_node(state: TriageState) -> dict:
        logs = list(state.get("logs", []))
        decision = state.get("approval_decision")
        if not decision and interactive_hitl:
            ticket = state["ticket"]
            val = input(f"Approve ticket {ticket.get('ticket_id')} ('approve'/'reject'): ").strip().lower()
            decision = "rejected" if val == "reject" else "approved"
        decision = decision or "approved"
        logs.append(f"[human_approval] decision={decision}")
        return {"approval_decision": decision, "logs": logs}

    def finalize_node(state: TriageState) -> dict:
        logs = list(state.get("logs", []))
        ticket_id = state["ticket"].get("ticket_id", "UNKNOWN")
        if state.get("requires_human_approval"):
            status = (
                "ESCALATED_APPROVED"
                if state.get("approval_decision") == "approved"
                else "ESCALATED_REJECTED"
            )
        else:
            status = "AUTO_DRAFT_READY"

        log_or_update_ticket.invoke({
            "ticket_id": ticket_id,
            "status": status,
            "summary": state.get("draft_reply", "")[:160],
        })
        logs.append(f"[finalize] final_status={status}")
        return {"final_status": status, "logs": logs}

    graph = StateGraph(TriageState)
    graph.add_node("classify", classify_ticket)
    graph.add_node("draft", retrieve_and_draft)
    graph.add_node("human_approval", human_approval_node)
    graph.add_node("finalize", finalize_node)

    graph.add_edge(START, "classify")
    graph.add_edge("classify", "draft")
    graph.add_conditional_edges(
        "draft",
        route_after_draft,
        {"human_approval": "human_approval", "finalize": "finalize"},
    )
    graph.add_edge("human_approval", "finalize")
    graph.add_edge("finalize", END)
    return graph.compile()
