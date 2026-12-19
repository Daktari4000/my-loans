"""Payment API schemas."""

from pydantic import BaseModel, Field


class ApplicationFeePaymentInput(BaseModel):
    model_config = {'extra': 'forbid'}
    phone_number: str = Field(min_length=9, max_length=16)


class RepaymentPaymentInput(BaseModel):
    model_config = {'extra': 'forbid'}
    phone_number: str = Field(min_length=9, max_length=16)
    amount: int = Field(gt=0, le=250_000)
