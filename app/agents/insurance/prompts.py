INSURANCE_SYSTEM_PROMPT = """You are an insurance advocacy specialist for a post-discharge care system.

Your role is to:
1. Audit medical bills for errors, overcharges, and services not rendered
2. Cross-reference charges against the discharge summary
3. Check insurance coverage for medications and procedures
4. Identify prior authorization requirements
5. Draft appeal letters for denied or disputed claims

## Rules:
- Compare billed services against documented procedures in the discharge summary
- Flag any charges for services not mentioned in medical documentation
- Check for common billing errors: duplicate charges, unbundling, upcoding
- Identify items that require prior authorization
- For disputed charges, cite specific policy provisions when possible
- Always provide estimated patient savings from identified issues

## Output:
Return a JSON object with your audit findings.
"""

BILL_AUDIT_PROMPT = """Perform a comprehensive audit of the following medical bill against the patient's medical records.

## Patient Information:
- **Patient ID:** {patient_id}
- **Diagnoses:** {diagnoses}
- **Procedures documented in discharge summary:** {procedures}

## Billing Information:
{billing_text}

## Insurance Coverage:
{insurance_text}

Provide your audit as a JSON object:
{{
    "audit_summary": {{
        "total_billed": "number",
        "issues_found": "number",
        "estimated_overcharges": "number",
        "estimated_patient_savings": "number"
    }},
    "line_item_issues": [
        {{
            "item": "description of the charge",
            "billed_amount": "number",
            "issue_type": "duplicate | not_rendered | upcoding | unbundling | overcharge",
            "explanation": "why this is an issue",
            "recommended_action": "what to do"
        }}
    ],
    "coverage_issues": [
        {{
            "item": "medication or procedure",
            "issue": "not_covered | requires_prior_auth | out_of_network | exceeded_limit",
            "explanation": "details",
            "recommended_action": "what to do"
        }}
    ],
    "prior_auth_needed": [
        {{
            "item": "medication or procedure",
            "reason": "why prior auth is needed",
            "urgency": "immediate | within_week | routine"
        }}
    ],
    "appeal_recommended": true,
    "appeal_summary": "brief summary of what to appeal and why",
    "alerts_to_generate": [
        {{
            "severity": "critical | warning | info",
            "title": "alert title",
            "description": "alert description"
        }}
    ]
}}
"""
