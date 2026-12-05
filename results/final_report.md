# Final Evaluation & Error Analysis Report

- **Total Scenarios Evaluated**: 10
- **Approval Routing Match Rate**: 4/10 (40.0%)
- **Mismatch Count**: 6

## Routing & Escalation Rules
- **Categories**: `Refund`, `Billing`, `Technical`, `Account`
- **Human-in-the-Loop (HITL) Triggers**: Refund amount strictly greater than **₹2,000**, security/unauthorized access/account lock requests, or permanent data deletion requests.
- **Routine Tickets**: Handled via automated policy retrieval and draft generation (`AUTO_DRAFT_READY`).

## Error Analysis (Mismatches)
- `TS-01` (TCK-201): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED
- `TS-03` (TCK-203): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED
- `TS-05` (TCK-205): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED
- `TS-06` (TCK-206): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED
- `TS-07` (TCK-207): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED
- `TS-10` (TCK-210): expected_approval=False, actual_approval=True, category=Technical, status=ESCALATED_APPROVED