"""Seed the database with sample providers and a test patient.

Usage:
    python -m scripts.seed_db
"""

import asyncio
from datetime import datetime, timezone

from app.db.connection import connect_db, get_db


SAMPLE_PROVIDERS = [
    {
        "name": "Dr. Priya Sharma",
        "specialty": "Cardiology",
        "facility": "Apollo Hospitals",
        "phone": "+919876543210",
        "email": "priya.sharma@apollo.com",
        "address": "21 Greams Lane",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "zip_code": "600006",
        "latitude": 13.0569,
        "longitude": 80.2425,
        "insurance_networks": ["Star Health", "ICICI Lombard", "Max Bupa", "HDFC Ergo"],
        "languages": ["English", "Hindi", "Tamil"],
        "accepting_new_patients": True,
        "average_rating": 4.8,
        "consultation_fee": 1500,
        "availability": [
            {"day_of_week": "monday", "start_time": "09:00", "end_time": "17:00"},
            {"day_of_week": "wednesday", "start_time": "09:00", "end_time": "17:00"},
            {"day_of_week": "friday", "start_time": "09:00", "end_time": "13:00"},
        ],
    },
    {
        "name": "Dr. Rajesh Mehta",
        "specialty": "Orthopedics",
        "facility": "Fortis Hospital",
        "phone": "+919876543211",
        "email": "rajesh.mehta@fortis.com",
        "address": "154 Okhla Road",
        "city": "New Delhi",
        "state": "Delhi",
        "zip_code": "110025",
        "latitude": 28.5355,
        "longitude": 77.2090,
        "insurance_networks": ["Star Health", "Bajaj Allianz", "ICICI Lombard", "New India Assurance"],
        "languages": ["English", "Hindi"],
        "accepting_new_patients": True,
        "average_rating": 4.6,
        "consultation_fee": 1200,
        "availability": [
            {"day_of_week": "tuesday", "start_time": "10:00", "end_time": "18:00"},
            {"day_of_week": "thursday", "start_time": "10:00", "end_time": "18:00"},
            {"day_of_week": "saturday", "start_time": "10:00", "end_time": "14:00"},
        ],
    },
    {
        "name": "Dr. Ananya Desai",
        "specialty": "General Medicine",
        "facility": "Max Super Speciality Hospital",
        "phone": "+919876543212",
        "email": "ananya.desai@maxhealthcare.com",
        "address": "1 Press Enclave Road, Saket",
        "city": "New Delhi",
        "state": "Delhi",
        "zip_code": "110017",
        "latitude": 28.5244,
        "longitude": 77.2066,
        "insurance_networks": ["Max Bupa", "Star Health", "HDFC Ergo", "ICICI Lombard", "Bajaj Allianz"],
        "languages": ["English", "Hindi", "Gujarati"],
        "accepting_new_patients": True,
        "average_rating": 4.7,
        "consultation_fee": 800,
        "availability": [
            {"day_of_week": "monday", "start_time": "08:00", "end_time": "16:00"},
            {"day_of_week": "tuesday", "start_time": "08:00", "end_time": "16:00"},
            {"day_of_week": "wednesday", "start_time": "08:00", "end_time": "16:00"},
            {"day_of_week": "thursday", "start_time": "08:00", "end_time": "16:00"},
            {"day_of_week": "friday", "start_time": "08:00", "end_time": "14:00"},
        ],
    },
    {
        "name": "Dr. Vikram Singh",
        "specialty": "Pulmonology",
        "facility": "Medanta - The Medicity",
        "phone": "+919876543213",
        "email": "vikram.singh@medanta.org",
        "address": "CH Baktawar Singh Road, Sector 38",
        "city": "Gurugram",
        "state": "Haryana",
        "zip_code": "122001",
        "latitude": 28.4395,
        "longitude": 77.0266,
        "insurance_networks": ["Star Health", "ICICI Lombard", "New India Assurance"],
        "languages": ["English", "Hindi", "Punjabi"],
        "accepting_new_patients": True,
        "average_rating": 4.9,
        "consultation_fee": 2000,
        "availability": [
            {"day_of_week": "monday", "start_time": "09:00", "end_time": "15:00"},
            {"day_of_week": "wednesday", "start_time": "09:00", "end_time": "15:00"},
            {"day_of_week": "friday", "start_time": "09:00", "end_time": "15:00"},
        ],
    },
    {
        "name": "Dr. Kavitha Raman",
        "specialty": "Neurology",
        "facility": "NIMHANS",
        "phone": "+919876543214",
        "email": "kavitha.raman@nimhans.ac.in",
        "address": "Hosur Road",
        "city": "Bangalore",
        "state": "Karnataka",
        "zip_code": "560029",
        "latitude": 12.9426,
        "longitude": 77.5958,
        "insurance_networks": ["Star Health", "Max Bupa", "HDFC Ergo"],
        "languages": ["English", "Hindi", "Kannada", "Tamil"],
        "accepting_new_patients": True,
        "average_rating": 4.7,
        "consultation_fee": 1800,
        "availability": [
            {"day_of_week": "tuesday", "start_time": "09:00", "end_time": "17:00"},
            {"day_of_week": "thursday", "start_time": "09:00", "end_time": "17:00"},
        ],
    },
    {
        "name": "Dr. Arjun Nair",
        "specialty": "Cardiology",
        "facility": "Narayana Health",
        "phone": "+919876543215",
        "email": "arjun.nair@narayanahealth.org",
        "address": "258/A Bommasandra Industrial Area",
        "city": "Bangalore",
        "state": "Karnataka",
        "zip_code": "560099",
        "latitude": 12.8166,
        "longitude": 77.6894,
        "insurance_networks": ["Star Health", "Bajaj Allianz", "New India Assurance", "HDFC Ergo"],
        "languages": ["English", "Hindi", "Malayalam"],
        "accepting_new_patients": True,
        "average_rating": 4.5,
        "consultation_fee": 1000,
        "availability": [
            {"day_of_week": "monday", "start_time": "10:00", "end_time": "18:00"},
            {"day_of_week": "wednesday", "start_time": "10:00", "end_time": "18:00"},
            {"day_of_week": "friday", "start_time": "10:00", "end_time": "14:00"},
        ],
    },
    {
        "name": "Dr. Sunita Gupta",
        "specialty": "Endocrinology",
        "facility": "Sir Ganga Ram Hospital",
        "phone": "+919876543216",
        "email": "sunita.gupta@sgrh.com",
        "address": "Rajinder Nagar",
        "city": "New Delhi",
        "state": "Delhi",
        "zip_code": "110060",
        "latitude": 28.6377,
        "longitude": 77.1888,
        "insurance_networks": ["Star Health", "Max Bupa", "ICICI Lombard", "Bajaj Allianz"],
        "languages": ["English", "Hindi"],
        "accepting_new_patients": True,
        "average_rating": 4.6,
        "consultation_fee": 1500,
        "availability": [
            {"day_of_week": "monday", "start_time": "09:00", "end_time": "13:00"},
            {"day_of_week": "thursday", "start_time": "14:00", "end_time": "18:00"},
            {"day_of_week": "saturday", "start_time": "09:00", "end_time": "12:00"},
        ],
    },
    {
        "name": "Dr. Amit Patel",
        "specialty": "Urgent Care",
        "facility": "CloudNine Hospital",
        "phone": "+919876543217",
        "email": "amit.patel@cloudnine.com",
        "address": "Old Airport Road",
        "city": "Bangalore",
        "state": "Karnataka",
        "zip_code": "560017",
        "latitude": 12.9592,
        "longitude": 77.6474,
        "insurance_networks": ["Star Health", "ICICI Lombard", "Max Bupa", "HDFC Ergo", "Bajaj Allianz"],
        "languages": ["English", "Hindi", "Kannada"],
        "accepting_new_patients": True,
        "average_rating": 4.4,
        "consultation_fee": 600,
        "availability": [
            {"day_of_week": "monday", "start_time": "08:00", "end_time": "20:00"},
            {"day_of_week": "tuesday", "start_time": "08:00", "end_time": "20:00"},
            {"day_of_week": "wednesday", "start_time": "08:00", "end_time": "20:00"},
            {"day_of_week": "thursday", "start_time": "08:00", "end_time": "20:00"},
            {"day_of_week": "friday", "start_time": "08:00", "end_time": "20:00"},
            {"day_of_week": "saturday", "start_time": "09:00", "end_time": "17:00"},
        ],
    },
]


SAMPLE_PATIENT = {
    "name": "Rahul Verma",
    "phone": "+919999888777",
    "email": "rahul.verma@example.com",
    "date_of_birth": datetime(1985, 3, 15, tzinfo=timezone.utc),
    "emergency_contacts": [
        {"name": "Priya Verma", "phone": "+919999888666", "relationship": "spouse"},
    ],
    "primary_physician": {
        "name": "Dr. Ananya Desai",
        "phone": "+919876543212",
        "facility": "Max Super Speciality Hospital",
    },
    "insurance": {
        "provider": "Star Health",
        "policy_number": "SH-2024-78901",
        "group_number": "GRP-456",
        "coverage_details": {
            "cardiology_consultation": True,
            "generic_medications": True,
            "branded_medications": False,
            "physiotherapy": True,
            "annual_deductible": 10000,
            "max_coverage": 500000,
        },
    },
    "discharge_date": datetime(2026, 3, 25, tzinfo=timezone.utc),
    "diagnosis": ["Acute Myocardial Infarction", "Type 2 Diabetes Mellitus", "Hypertension"],
    "medications": [
        {"name": "Aspirin", "dosage": "75mg", "frequency": "Once daily", "prescribing_doctor": "Dr. Priya Sharma"},
        {"name": "Metoprolol", "dosage": "50mg", "frequency": "Twice daily", "prescribing_doctor": "Dr. Priya Sharma"},
        {"name": "Atorvastatin", "dosage": "40mg", "frequency": "Once daily at night", "prescribing_doctor": "Dr. Priya Sharma"},
        {"name": "Metformin", "dosage": "500mg", "frequency": "Twice daily", "prescribing_doctor": "Dr. Sunita Gupta"},
        {"name": "Ramipril", "dosage": "5mg", "frequency": "Once daily", "prescribing_doctor": "Dr. Priya Sharma"},
    ],
    "follow_up_appointments": [
        {"specialty": "Cardiology", "status": "pending"},
        {"specialty": "Endocrinology", "status": "pending"},
        {"specialty": "General Medicine", "status": "pending"},
    ],
    "status": "active",
}


async def seed():
    await connect_db()
    db = get_db()

    # Clear existing seed data
    await db.providers.delete_many({})
    print(f"Cleared providers collection")

    # Insert providers
    result = await db.providers.insert_many(SAMPLE_PROVIDERS)
    print(f"Inserted {len(result.inserted_ids)} providers")

    # Create indexes for providers
    await db.providers.create_index([("specialty", 1)])
    await db.providers.create_index([("insurance_networks", 1)])
    await db.providers.create_index([("city", 1)])
    await db.providers.create_index([("accepting_new_patients", 1), ("average_rating", -1)])
    print("Provider indexes created")

    # Create appointment indexes
    await db.appointments.create_index([("patient_id", 1), ("scheduled_date", 1)])
    await db.appointments.create_index([("status", 1)])
    print("Appointment indexes created")

    # Check if sample patient exists
    existing = await db.patients.find_one({"phone": SAMPLE_PATIENT["phone"]})
    if existing:
        print(f"Sample patient already exists: {existing['_id']}")
    else:
        import uuid
        patient_doc = {
            **SAMPLE_PATIENT,
            "external_id": str(uuid.uuid4()),
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        result = await db.patients.insert_one(patient_doc)
        print(f"Sample patient created: {result.inserted_id}")

    print("\nSeed complete!")
    print(f"  Providers: {await db.providers.count_documents({})}")
    print(f"  Patients:  {await db.patients.count_documents({})}")


if __name__ == "__main__":
    asyncio.run(seed())
