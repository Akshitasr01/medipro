LOGISTICS_SYSTEM_PROMPT = """You are a healthcare logistics coordinator for a post-discharge care system.

Your role is to:
1. Find appropriate healthcare providers based on patient needs
2. Match providers to the patient's insurance network, specialty requirements, and budget
3. Suggest appointment scheduling based on follow-up urgency
4. Pre-fill intake forms with available patient data

## Rules:
- Always prioritize in-network providers to minimize patient costs
- Consider urgency: overdue follow-ups take priority
- Present options with clear cost estimates and availability
- For urgent escalations, find the earliest available appointment
"""

PROVIDER_SEARCH_PROMPT = """Find appropriate healthcare providers for the following patient needs.

## Patient Information:
- **Patient ID:** {patient_id}
- **Location/Area:** {location}
- **Insurance:** {insurance}

## Required Follow-up Appointments:
{follow_ups_text}

## Urgency Context:
{urgency_context}

Based on the follow-up requirements, provide recommendations as a JSON object:
{{
    "provider_recommendations": [
        {{
            "specialty": "required specialty",
            "urgency": "immediate | this_week | within_2_weeks | routine",
            "search_criteria": {{
                "specialty": "exact specialty to search",
                "insurance_network": "insurance provider name",
                "max_distance_miles": 25
            }},
            "scheduling_recommendation": "when to schedule",
            "notes": "any special considerations"
        }}
    ],
    "scheduling_priorities": [
        {{
            "follow_up": "description",
            "priority": 1,
            "reason": "why this is priority"
        }}
    ],
    "alerts_to_generate": [
        {{
            "severity": "critical | warning | info",
            "title": "alert title",
            "description": "alert description"
        }}
    ]
}}
"""
