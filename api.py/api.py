from typing import Literal, Optional
from fastapi import FastAPI
from pydantic import BaseModel
from triage_agent import build_triage_graph

app = FastAPI(title="Customer Support Ticket Triage API", version="1.0.0")
graph = build_triage_graph(interactive_hitl=False)


class TicketRequest(BaseModel):
    ticket_id: str
    customer: str
    subject: str
    message: str
    refund_amount: float = 0.0
    approval_decision: Optional[Literal["approved", "rejected"]] = None


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/triage")
def triage_ticket(req: TicketRequest):
    state_in = {
        "ticket": {
            "ticket_id": req.ticket_id,
            "customer": req.customer,
            "subject": req.subject,
            "message": req.message,
            "refund_amount": req.refund_amount,
        },
        "logs": [],
    }
    if req.approval_decision:
        state_in["approval_decision"] = req.approval_decision

    result = graph.invoke(state_in)
    return {
        "ticket_id": req.ticket_id,
        "category": result.get("category"),
        "urgency": result.get("urgency"),
        "requires_human_approval": result.get("requires_human_approval"),
        "draft_reply": result.get("draft_reply"),
        "final_status": result.get("final_status"),
    }
