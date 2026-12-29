from pydantic import BaseModel, Field


class WelcomeResponse(BaseModel):
    message: str = Field(min_length=1)
