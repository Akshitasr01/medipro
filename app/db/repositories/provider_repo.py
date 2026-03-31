from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.provider import Provider, ProviderSearchQuery


def _doc_to_provider(doc: dict) -> Provider:
    return Provider(
        id=str(doc["_id"]),
        name=doc["name"],
        specialty=doc["specialty"],
        facility=doc.get("facility", ""),
        phone=doc.get("phone", ""),
        email=doc.get("email", ""),
        address=doc.get("address", ""),
        city=doc.get("city", ""),
        state=doc.get("state", ""),
        zip_code=doc.get("zip_code", ""),
        latitude=doc.get("latitude", 0.0),
        longitude=doc.get("longitude", 0.0),
        insurance_networks=doc.get("insurance_networks", []),
        languages=doc.get("languages", ["English"]),
        accepting_new_patients=doc.get("accepting_new_patients", True),
        average_rating=doc.get("average_rating", 0.0),
        consultation_fee=doc.get("consultation_fee", 0.0),
        availability=doc.get("availability", []),
    )


async def search_providers(
    db: AsyncIOMotorDatabase, query: ProviderSearchQuery
) -> list[Provider]:
    """Search providers by specialty, insurance, city, fee."""
    mongo_query: dict = {}

    # Case-insensitive specialty match
    mongo_query["specialty"] = {"$regex": query.specialty, "$options": "i"}

    if query.insurance_network:
        mongo_query["insurance_networks"] = {
            "$regex": query.insurance_network, "$options": "i"
        }

    if query.city:
        mongo_query["city"] = {"$regex": query.city, "$options": "i"}

    if query.max_fee:
        mongo_query["consultation_fee"] = {"$lte": query.max_fee}

    if query.accepting_new:
        mongo_query["accepting_new_patients"] = True

    cursor = (
        db.providers
        .find(mongo_query)
        .sort("average_rating", -1)
        .limit(query.limit)
    )
    return [_doc_to_provider(doc) async for doc in cursor]


async def get_provider(db: AsyncIOMotorDatabase, provider_id: str) -> Provider | None:
    doc = await db.providers.find_one({"_id": ObjectId(provider_id)})
    return _doc_to_provider(doc) if doc else None


async def insert_providers(db: AsyncIOMotorDatabase, providers: list[dict]) -> int:
    """Bulk insert providers (used by seed script)."""
    if not providers:
        return 0
    result = await db.providers.insert_many(providers)
    return len(result.inserted_ids)
