from src.services.welcome_service import get_welcome_response
from src.validators.welcome_validator import WelcomeResponse


def get_welcome() -> WelcomeResponse:
    return get_welcome_response()
