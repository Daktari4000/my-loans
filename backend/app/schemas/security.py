from pydantic import BaseModel, ConfigDict, Field


class LastFourInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    last4: str = Field(min_length=4, max_length=4, pattern=r"^\d{4}$")


class IdentityResult(BaseModel):
    verified: bool
    message: str


class ProfileResult(BaseModel):
    user_id: str
    email: str | None = None
    account_type: str
    role: str | None = None
