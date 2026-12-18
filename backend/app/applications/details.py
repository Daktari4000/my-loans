"""Business details recorded with a loan application."""

FIELDS = {
    "product", "purpose", "description", "business_type", "county",
    "years_in_business", "monthly_income", "business_registration",
    "business_bank", "repayment_method",
}


def application_details(values):
    """Return a normalized snapshot of the business information supplied."""
    if not isinstance(values, dict) or set(values) - FIELDS:
        raise ValueError("Unsupported application details")
    result = {}
    for name, value in values.items():
        if not isinstance(value, str):
            raise ValueError("Application detail values must be text")
        value = value.strip()
        limit = 2000 if name == "description" else 160
        if len(value) > limit:
            raise ValueError("Application detail exceeds the allowed length")
        result[name] = value
    return result
