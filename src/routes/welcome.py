from fastapi import APIRouter

from src.controllers.welcome_controller import get_welcome
from src.validators.welcome_validator import WelcomeResponse

router = APIRouter()


@router.get("/", response_model=WelcomeResponse)
async def welcome() -> WelcomeResponse:
    return get_welcome()
