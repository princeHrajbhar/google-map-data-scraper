from src.validators.welcome_validator import WelcomeResponse


def get_welcome_response() -> WelcomeResponse:
    return WelcomeResponse(message="Welcome to this project")
