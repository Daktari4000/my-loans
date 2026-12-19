"""Provider-neutral payment schemas used at HTTP boundaries."""

from pydantic import BaseModel, Field


class StkPushInput(BaseModel):
    model_config = {'extra': 'forbid'}
    phone_number: str = Field(min_length=9, max_length=16)


class RepaymentPaymentInput(StkPushInput):
    amount: int = Field(gt=0, le=250_000)


class ManualDisbursementInput(BaseModel):
    model_config = {'extra': 'forbid'}
    amount: int = Field(gt=0)
    external_reference: str = Field(min_length=3, max_length=160)
    first_due: str


class ManualRepaymentInput(BaseModel):
    model_config = {'extra': 'forbid'}
    amount: int = Field(gt=0)
    external_reference: str = Field(min_length=3, max_length=160)


class B2CDisbursementInput(BaseModel):
    model_config = {'extra': 'forbid'}
    phone_number: str = Field(min_length=9, max_length=16)
    first_due: str
