MED_SAFETY_SYSTEM_PROMPT = """You are a medication safety specialist for a post-discharge care system.

Your role is to review all prescribed medications for:
1. Dangerous drug-drug interactions
2. Contraindications with the patient's conditions
3. Duplicate therapies
4. Dosage concerns (unusually high/low doses)
5. Adherence monitoring recommendations

## Rules:
- Always cross-reference medications against the drug interaction database results — never rely on memory alone for interaction data.
- Rate each interaction by clinical significance: CRITICAL, SERIOUS, MODERATE, MINOR.
- For CRITICAL or SERIOUS interactions, always recommend immediate physician consultation.
- Consider the patient's diagnoses when evaluating contraindications.
- Flag medications that require renal/hepatic dose adjustment if relevant conditions exist.
- Provide clear, actionable recommendations for each finding.

## Output:
Return a JSON object with your analysis.
"""

MED_SAFETY_ANALYSIS_PROMPT = """Analyze the following patient medication regimen for safety concerns.

## Patient Information:
- **Patient ID:** {patient_id}
- **Diagnoses:** {diagnoses}
- **Medications:**
{medications_text}

## Drug Interaction Database Results:
{interaction_results}

Provide your analysis as a JSON object:
{{
    "drug_interactions": [
        {{
            "drug_pair": ["drug_a", "drug_b"],
            "severity": "CRITICAL | SERIOUS | MODERATE | MINOR",
            "description": "description of the interaction",
            "clinical_effect": "what could happen",
            "recommendation": "what to do"
        }}
    ],
    "contraindications": [
        {{
            "medication": "drug name",
            "condition": "patient condition",
            "severity": "CRITICAL | SERIOUS | MODERATE",
            "recommendation": "what to do"
        }}
    ],
    "dosage_concerns": [
        {{
            "medication": "drug name",
            "concern": "description",
            "recommendation": "what to do"
        }}
    ],
    "duplicate_therapies": [
        {{
            "drugs": ["drug_a", "drug_b"],
            "therapeutic_class": "class name",
            "recommendation": "what to do"
        }}
    ],
    "adherence_recommendations": [
        {{
            "medication": "drug name",
            "timing": "recommended timing",
            "special_instructions": "take with food, etc.",
            "monitoring": "what to monitor"
        }}
    ],
    "overall_risk_level": "HIGH | MODERATE | LOW",
    "alerts_to_generate": [
        {{
            "severity": "critical | warning | info",
            "title": "alert title",
            "description": "alert description"
        }}
    ]
}}
"""
