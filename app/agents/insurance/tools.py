"""Tools for the Insurance Advocate Agent.

Provides bill auditing, coverage verification, and appeal letter generation.
"""

import json

import structlog
from langchain_core.tools import tool

from app.db.connection import get_db

logger = structlog.get_logger()


@tool
async def compare_bill_to_discharge(
    bill_line_items: list[dict],
    documented_procedures: list[str],
) -> str:
    """Cross-reference billed services against documented procedures in the discharge summary.

    Args:
        bill_line_items: List of dicts with 'description' and 'charges' keys.
        documented_procedures: List of procedures documented in the discharge summary.

    Returns:
        JSON with flagged discrepancies.
    """
    documented_lower = {p.lower() for p in documented_procedures}
    flags = []

    for item in bill_line_items:
        desc = item.get("description", "").lower()
        charges = item.get("charges", 0)

        # Check if billed service matches any documented procedure
        # Use word-level overlap for fuzzy matching
        desc_words = set(desc.split())
        matched = any(
            proc in desc or desc in proc
            or len(desc_words & set(proc.split())) >= 2
            for proc in documented_lower
        )

        if not matched and charges > 0:
            flags.append({
                "item": item.get("description", "Unknown"),
                "charges": charges,
                "issue": "not_documented",
                "explanation": "This charge does not match any documented procedure in the discharge summary",
            })

    # Check for duplicate charges
    seen_descriptions = {}
    for item in bill_line_items:
        desc = item.get("description", "").lower().strip()
        if desc in seen_descriptions:
            flags.append({
                "item": item.get("description", "Unknown"),
                "charges": item.get("charges", 0),
                "issue": "possible_duplicate",
                "explanation": f"This appears to be a duplicate of a previous charge",
            })
        seen_descriptions[desc] = item

    return json.dumps({
        "flags": flags,
        "total_flagged_amount": sum(f.get("charges", 0) for f in flags),
        "total_items_reviewed": len(bill_line_items),
        "total_flags": len(flags),
    })


@tool
async def check_insurance_coverage(
    patient_id: str,
    items_to_check: list[str],
) -> str:
    """Check which items are covered by the patient's insurance policy.

    Args:
        patient_id: The patient's database ID.
        items_to_check: List of medication names or procedure descriptions to verify coverage.

    Returns:
        JSON with coverage status for each item.
    """
    from app.db.repositories import patient_repo

    db = get_db()
    patient = await patient_repo.get_patient(db, patient_id)

    if not patient or not patient.insurance:
        return json.dumps({"error": "Patient insurance information not available"})

    # In a production system, this would query the insurance provider's API.
    # For now, return the coverage details we have and flag items for manual verification.
    coverage_details = patient.insurance.coverage_details

    results = []
    for item in items_to_check:
        item_lower = item.lower()
        status = "unknown"
        notes = "Coverage needs manual verification with insurance provider"

        # Check against known coverage details
        for key, value in coverage_details.items():
            if item_lower in key.lower() or key.lower() in item_lower:
                status = "covered" if value else "not_covered"
                notes = f"Per policy details: {key} = {value}"
                break

        results.append({
            "item": item,
            "coverage_status": status,
            "insurance_provider": patient.insurance.provider,
            "policy_number": patient.insurance.policy_number,
            "notes": notes,
        })

    return json.dumps({
        "coverage_results": results,
        "insurance_provider": patient.insurance.provider,
        "items_checked": len(results),
        "items_covered": sum(1 for r in results if r["coverage_status"] == "covered"),
        "items_unknown": sum(1 for r in results if r["coverage_status"] == "unknown"),
    })


@tool
async def generate_appeal_letter(
    patient_id: str,
    denied_items: list[dict],
    reason_for_appeal: str,
) -> str:
    """Generate a formal insurance appeal letter for denied claims.

    Args:
        patient_id: The patient's database ID.
        denied_items: List of dicts with 'item', 'amount', and 'denial_reason' keys.
        reason_for_appeal: Summary of why these items should be covered.

    Returns:
        JSON with the generated appeal letter content.
    """
    from app.db.repositories import patient_repo

    db = get_db()
    patient = await patient_repo.get_patient(db, patient_id)

    if not patient:
        return json.dumps({"error": "Patient not found"})

    insurance_info = ""
    if patient.insurance:
        insurance_info = (
            f"Insurance Provider: {patient.insurance.provider}\n"
            f"Policy Number: {patient.insurance.policy_number}\n"
            f"Group Number: {patient.insurance.group_number}"
        )

    items_text = "\n".join(
        f"  - {item['item']}: ${item.get('amount', 'N/A')} "
        f"(Denial reason: {item.get('denial_reason', 'Not specified')})"
        for item in denied_items
    )

    total_amount = sum(item.get("amount", 0) for item in denied_items if isinstance(item.get("amount"), (int, float)))

    letter = {
        "type": "insurance_appeal",
        "patient_name": patient.name,
        "insurance_info": insurance_info,
        "denied_items": denied_items,
        "total_disputed_amount": total_amount,
        "appeal_body": (
            f"Dear Claims Review Department,\n\n"
            f"I am writing to formally appeal the denial of the following claims "
            f"for patient {patient.name}:\n\n"
            f"{items_text}\n\n"
            f"Total disputed amount: ${total_amount:.2f}\n\n"
            f"Reason for appeal:\n{reason_for_appeal}\n\n"
            f"The above services were medically necessary as part of the patient's "
            f"post-discharge care plan following diagnoses of: "
            f"{', '.join(patient.diagnosis) if patient.diagnosis else 'as documented'}.\n\n"
            f"I respectfully request a full review of these denied claims. "
            f"Supporting medical documentation is available upon request.\n\n"
            f"Sincerely,\n"
            f"Patient Advocacy Team\n"
            f"On behalf of {patient.name}"
        ),
        "status": "draft",
    }

    return json.dumps(letter)
