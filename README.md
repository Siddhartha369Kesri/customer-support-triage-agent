# Customer Support Ticket Triage Agent (LangGraph + FastAPI)

An agentic customer support triage workflow built with Python, LangGraph, LangChain, Pydantic, Google Gemini, and FastAPI. It classifies incoming tickets, retrieves relevant support policies, drafts responses, and routes high-risk or high-value cases through human-in-the-loop (HITL) approval.

## Workflow & Routing Rules
- **Nodes**: `classify` -> `draft` -> `human_approval` (when needed) -> `finalize`.
- **HITL Escalation Triggers**: Refund amount greater than ₹2,000, security/unauthorized access/account lock issues, or permanent data deletion requests.
- **Final Statuses**: `AUTO_DRAFT_READY`, `ESCALATED_APPROVED`, or `ESCALATED_REJECTED`.


