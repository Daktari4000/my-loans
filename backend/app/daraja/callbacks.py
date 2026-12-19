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


@dataclass(frozen=True)
class B2CCallback:
    result_type: int | None
    result_code: int
    result_description: str
    originator_conversation_id: str
    conversation_id: str
    transaction_id: str | None
    amount_minor: int | None
    result_parameters: dict[str, object]

    @property
    def successful(self) -> bool:
        return self.result_code == 0 and bool(self.transaction_id)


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


def parse_b2c_callback(payload: dict) -> B2CCallback:
    """Parse the Daraja B2C Result envelope without trusting its outcome."""
    if not isinstance(payload, dict) or not isinstance(payload.get('Result'), dict):
        raise ValueError('Invalid B2C callback shape')
    result = payload['Result']
    try:
        result_code = int(result.get('ResultCode'))
    except (TypeError, ValueError) as exc:
        raise ValueError('Invalid B2C result code') from exc
    result_type = result.get('ResultType')
    if result_type is not None:
        try:
            result_type = int(result_type)
        except (TypeError, ValueError) as exc:
            raise ValueError('Invalid B2C result type') from exc
    description = _required_text(result.get('ResultDesc') or 'No provider description', 'B2C result description', 512)
    originator = _required_text(result.get('OriginatorConversationID'), 'originator conversation identifier')
    conversation = _required_text(result.get('ConversationID'), 'conversation identifier')
    parameters = result.get('ResultParameters') or {}
    items = parameters.get('ResultParameter', []) if isinstance(parameters, dict) else []
    if not isinstance(items, list) or len(items) > 40:
        raise ValueError('Invalid B2C result parameters')
    values: dict[str, object] = {}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Invalid B2C result parameter')
        key = _required_text(item.get('Key'), 'B2C result parameter key', 96)
        if key in values:
            raise ValueError('Duplicate B2C result parameter')
        values[key] = item.get('Value')
    transaction_id = values.get('TransactionID')
    if transaction_id is not None:
        transaction_id = _required_text(transaction_id, 'B2C transaction identifier', 96)
    amount_minor = None
    if values.get('TransactionAmount') is not None:
        try:
            amount = int(values['TransactionAmount'])
            if amount <= 0:
                raise ValueError
            amount_minor = amount * 100
        except (TypeError, ValueError) as exc:
            raise ValueError('Invalid B2C transaction amount') from exc
    return B2CCallback(
        result_type=result_type,
        result_code=result_code,
        result_description=description,
        originator_conversation_id=originator,
        conversation_id=conversation,
        transaction_id=transaction_id,
        amount_minor=amount_minor,
        result_parameters=values,
    )


def b2c_event_key(callback: B2CCallback) -> str:
    suffix = callback.transaction_id or str(callback.result_code)
    return f'{callback.conversation_id}:{suffix}'
