"""Strict parsing for the asynchronous STK Push callback shape."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class StkCallback:
    merchant_request_id: str
    checkout_request_id: str
    result_code: int
    result_description: str
    amount_minor: int | None
    receipt: str | None
    phone_number: str | None
    transaction_date: str | None

    @property
    def successful(self) -> bool:
        return self.result_code == 0 and self.amount_minor is not None and bool(self.receipt)


def payload_sha256(payload: dict) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def _required_text(value, name: str, limit: int = 160) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f'Invalid {name}')
    return value.strip()


def parse_stk_callback(payload: dict) -> StkCallback:
    if not isinstance(payload, dict):
        raise ValueError('Invalid callback payload')
    callback = ((payload.get('Body') or {}).get('stkCallback') if isinstance(payload.get('Body'), dict) else None)
    if not isinstance(callback, dict):
        raise ValueError('Invalid STK callback shape')
    merchant = _required_text(callback.get('MerchantRequestID'), 'merchant request identifier')
    checkout = _required_text(callback.get('CheckoutRequestID'), 'checkout request identifier')
    try:
        result_code = int(callback.get('ResultCode'))
    except (TypeError, ValueError) as exc:
        raise ValueError('Invalid provider result code') from exc
    description = _required_text(callback.get('ResultDesc') or 'No provider description', 'provider description')
    metadata = callback.get('CallbackMetadata') or {}
    items = metadata.get('Item', []) if isinstance(metadata, dict) else []
    if not isinstance(items, list) or len(items) > 20:
        raise ValueError('Invalid callback metadata')
    values: dict[str, object] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Invalid callback metadata item')
        name = _required_text(item.get('Name'), 'callback metadata name', 64)
        if name in values:
            raise ValueError('Duplicate callback metadata')
        values[name] = item.get('Value')
    amount_minor = None
    if values.get('Amount') is not None:
        try:
            amount = int(values['Amount'])
            if amount <= 0:
                raise ValueError
            amount_minor = amount * 100
        except (TypeError, ValueError) as exc:
            raise ValueError('Invalid callback amount') from exc
    receipt = values.get('MpesaReceiptNumber')
    if receipt is not None:
        receipt = _required_text(receipt, 'provider receipt', 64)
    phone = values.get('PhoneNumber')
    phone = str(phone) if phone is not None else None
    transaction_date = str(values['TransactionDate']) if values.get('TransactionDate') is not None else None
    if result_code == 0 and (amount_minor is None or receipt is None):
        raise ValueError('Successful callback is missing payment metadata')
    return StkCallback(merchant, checkout, result_code, description, amount_minor, receipt, phone, transaction_date)


def event_key(callback: StkCallback) -> str:
    suffix = callback.receipt or str(callback.result_code)
    return f'{callback.checkout_request_id}:{suffix}'
