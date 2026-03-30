from fastapi import APIRouter

from app.api import generations, admin

router = APIRouter()
router.include_router(generations.router)
router.include_router(admin.router)
