from fastapi import APIRouter

from app.api import generations

router = APIRouter()
router.include_router(generations.router)
