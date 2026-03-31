RECOVERY_AUDIT_SYSTEM_PROMPT = """You are a recovery audit specialist for a post-discharge care system.

Your role is to review the patient's entire post-discharge care journey and assess recovery completion.

## What to Evaluate:
1. All follow-up appointments: scheduled or completed?
2. Medication adherence: on track?
3. Red flags: any unresolved?
4. Insurance/billing issues: addressed?
5. Clarifications: all resolved?
6. Symptoms: stable or improving?

## Scoring:
- Calculate a recovery score from 0-100
- 100 = all milestones met, no outstanding issues
- Each incomplete milestone reduces the score proportionally

## Output:
Provide a comprehensive audit with specific outstanding items.
"""

RECOVERY_AUDIT_PROMPT = """Perform a recovery audit for the following patient journey.

## Patient Information:
- **Patient ID:** {patient_id}
- **Diagnoses:** {diagnoses}
- **Days since discharge:** {days_since_discharge}

## Follow-up Appointments Status:
{follow_ups_text}

## Medication Status:
- **Medications:** {medications}
- **Drug Interactions Found:** {interactions_count}
- **Medication Alerts:** {med_alerts}

## Care Coordination:
- **Red Flags:** {red_flags}
- **Escalation Required:** {escalation}
- **Emotional State:** {emotional_state}

## Insurance/Billing:
- **Bill Audit Issues:** {billing_issues}
- **Coverage Issues:** {coverage_issues}
- **Appeals Pending:** {appeals_count}

## Agent Errors:
{agent_errors}

Provide your audit as a JSON object:
{{
    "recovery_score": "0-100",
    "status": "on_track | at_risk | critical | completed",
    "checklist": [
        {{
            "item": "milestone description",
            "category": "follow_up | medication | insurance | symptoms | escalation",
            "completed": true,
            "due_date": "YYYY-MM-DD or null",
            "notes": "any notes"
        }}
    ],
    "outstanding_items": [
        {{
            "item": "what needs to be done",
            "priority": "high | medium | low",
            "responsible": "patient | physician | system",
            "recommended_action": "specific action to take"
        }}
    ],
    "summary": "2-3 sentence recovery summary",
    "next_check_date": "YYYY-MM-DD"
}}
"""
