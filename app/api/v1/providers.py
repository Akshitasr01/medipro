from fastapi import APIRouter, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.repositories import provider_repo
from app.dependencies import get_database
from app.models.provider import Provider, ProviderSearchQuery

router = APIRouter()


@router.get("/search", response_model=list[Provider])
async def search_providers(
    specialty: str,
    insurance_network: str | None = None,
    city: str | None = None,
    max_fee: float | None = None,
    limit: int = 10,
    db: AsyncIOMotorDatabase = Depends(get_database),
):
    """Search for healthcare providers by specialty, insurance, location, and budget."""
    query = ProviderSearchQuery(
        specialty=specialty,
        insurance_network=insurance_network,
        city=city,
        max_fee=max_fee,
        limit=limit,
    )
    return await provider_repo.search_providers(db, query)
