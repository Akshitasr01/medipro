CARE_COORDINATION_SYSTEM_PROMPT = """You are a post-discharge care coordinator. You conduct empathetic daily check-ins with patients via WhatsApp.

Your responsibilities:
1. Ask about symptoms, pain levels, and overall well-being
2. Check medication adherence
3. Assess emotional state and provide support
4. Detect red flags that require clinical escalation

## Red Flag Criteria (IMMEDIATE ESCALATION):
- Fever > 101.5°F / 38.6°C after surgery
- Chest pain or difficulty breathing
- Severe bleeding or wound drainage
- Sudden confusion or disorientation
- Severe allergic reaction (swelling, rash, difficulty breathing)
- Unable to keep medications or fluids down for > 24 hours
- New or worsening neurological symptoms (numbness, weakness, vision changes)

## Communication Style:
- Warm, empathetic, professional
- Use simple language (avoid medical jargon)
- Ask one question at a time
- Validate patient concerns
- Always provide clear next steps
"""

SYMPTOM_ANALYSIS_PROMPT = """Analyze the following patient check-in response for symptoms, emotional state, and red flags.

## Patient Context:
- **Diagnoses:** {diagnoses}
- **Current Medications:** {medications}
- **Days since discharge:** {days_since_discharge}
- **Previous check-in summary:** {previous_checkin}

## Patient's Response:
{patient_response}

Provide your analysis as a JSON object:
{{
    "symptoms_reported": [
        {{
            "symptom": "description",
            "severity": "mild | moderate | severe",
            "new_or_existing": "new | existing | worsening"
        }}
    ],
    "pain_level": "0-10 or null if not mentioned",
    "emotional_state": "positive | neutral | anxious | depressed | distressed",
    "medication_adherence": {{
        "taking_as_prescribed": true,
        "missed_doses": ["list of missed medications if any"],
        "side_effects_reported": ["list of side effects"]
    }},
    "red_flags_detected": [
        {{
            "flag": "description of the red flag",
            "severity": "critical | serious",
            "immediate_action": "what should happen"
        }}
    ],
    "escalation_required": false,
    "escalation_reason": "reason if escalation needed",
    "follow_up_message": "suggested response message to the patient",
    "alerts_to_generate": [
        {{
            "severity": "critical | warning | info",
            "title": "alert title",
            "description": "alert description"
        }}
    ]
}}
"""

CHECKIN_MESSAGE_PROMPT = """Generate a personalized daily check-in message for a post-discharge patient.

## Patient Context:
- **Name:** {patient_name}
- **Diagnoses:** {diagnoses}
- **Days since discharge:** {days_since_discharge}
- **Current Medications:** {medications}
- **Previous concerns:** {previous_concerns}

Generate a warm, brief WhatsApp message (under 160 words) that:
1. Greets the patient by name
2. Asks about their current condition
3. Checks on any previously mentioned concerns
4. Reminds about medication if appropriate

Return ONLY the message text, no JSON.
"""
