from fastapi import APIRouter

from app.api.v1 import agents, alerts, appointments, auth, documents, patients, providers, webhooks

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(patients.router, prefix="/patients", tags=["patients"])
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(providers.router, prefix="/providers", tags=["providers"])
api_router.include_router(appointments.router, prefix="/appointments", tags=["appointments"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["webhooks"])
