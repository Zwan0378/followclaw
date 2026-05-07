from fastapi import APIRouter

from app.api.auth          import router as auth_router
from app.api.conversations import router as conversations_router
from app.api.websocket     import router as websocket_router

# Master router — every sub-router is registered here.
# main.py includes only this one router.
api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(conversations_router)
api_router.include_router(websocket_router)

# Future routers slot in below — uncomment as we build them:
# from app.api.patients   import router as patients_router
# from app.api.discharges import router as discharges_router
# from app.api.followups  import router as followups_router
# from app.api.dashboard  import router as dashboard_router
# api_router.include_router(patients_router)
# api_router.include_router(discharges_router)
# api_router.include_router(followups_router)
# api_router.include_router(dashboard_router)
