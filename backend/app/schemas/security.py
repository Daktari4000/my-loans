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


class StaffProvisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    auth_user_id: str = Field(min_length=36, max_length=36)
    email: str = Field(min_length=3, max_length=320)
    role: str = Field(pattern=r"^(super_admin|operations_manager|loan_officer|finance_officer|risk_officer|customer_support|auditor)$")


class StaffStatusInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern=r"^(invited|active|suspended|disabled)$")
