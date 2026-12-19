"""Safaricom B2C disbursement callback orchestration.

An accepted B2C request is not a completed disbursement.  The loan and ledger
are created only after a callback matches the stored provider conversation,
the result is successful, the amount is present and correct, and the provider
transaction identifier has not already been used.
"""

from datetime import date
from decimal import Decimal

from app.daraja.callbacks import b2c_event_key, parse_b2c_callback, payload_sha256


def process_b2c_callback(store, payload: dict) -> dict:
    callback = parse_b2c_callback(payload)
    digest = payload_sha256(payload)
    attempt = store.find_disbursement_attempt_for_callback(
        callback.originator_conversation_id,
        callback.conversation_id,
    )
    attempt_id = str(attempt[0]) if attempt else None
    key = b2c_event_key(callback)
    transaction_owner = (
        store.find_disbursement_attempt_by_transaction(callback.transaction_id)
        if callback.transaction_id else None
    )
    valid_match = bool(
        attempt
        and attempt[4] in {'submitting', 'submitted'}
        and callback.successful
        and callback.amount_minor == int(attempt[2])
        and (not attempt[5] or attempt[5] == callback.transaction_id)
        and (not transaction_owner or str(transaction_owner[0]) == attempt_id)
    )
    inserted = store.record_disbursement_provider_event(
        provider_event_key=key,
        attempt_id=attempt_id,
        payload_hash=digest,
        processing_status='processed' if valid_match else 'rejected',
    )
    if not inserted:
        return {'status': 'duplicate', 'attempt_id': attempt_id, 'provider_event_key': key}
    if not attempt:
        return {'status': 'unmatched', 'attempt_id': None, 'provider_event_key': key}
    if attempt[4] == 'confirmed':
        return {'status': 'duplicate', 'attempt_id': attempt_id, 'provider_event_key': key}
    if attempt[4] not in {'submitting', 'submitted'}:
        return {'status': 'ignored_state', 'attempt_id': attempt_id, 'provider_event_key': key}
    if not callback.successful:
        store.fail_disbursement_attempt(
            attempt_id,
            result_code=str(callback.result_code),
            result_description=callback.result_description,
        )
        return {'status': 'failed', 'attempt_id': attempt_id, 'provider_event_key': key}
    if callback.amount_minor != int(attempt[2]):
        store.fail_disbursement_attempt(
            attempt_id,
            result_code=str(callback.result_code),
            result_description='B2C amount did not match the approved principal',
        )
        return {'status': 'amount_mismatch', 'attempt_id': attempt_id, 'provider_event_key': key}
    if attempt[5] and attempt[5] != callback.transaction_id:
        store.fail_disbursement_attempt(
            attempt_id,
            result_code=str(callback.result_code),
            result_description='B2C transaction reference was reused',
        )
        return {'status': 'transaction_reused', 'attempt_id': attempt_id, 'provider_event_key': key}
    if transaction_owner and str(transaction_owner[0]) != attempt_id:
        store.fail_disbursement_attempt(
            attempt_id,
            result_code=str(callback.result_code),
            result_description='B2C transaction reference was already used',
        )
        return {'status': 'transaction_reused', 'attempt_id': attempt_id, 'provider_event_key': key}

    first_due = date.fromisoformat(str(attempt[3]))
    loan_id = store.record_confirmed_disbursement(
        attempt[1], Decimal(int(attempt[2])) / Decimal(100), callback.transaction_id,
        first_due, key=f'b2c-confirm:{attempt_id}',
    )
    store.complete_disbursement_attempt(
        attempt_id,
        transaction_id=callback.transaction_id,
        result_code=str(callback.result_code),
        result_description=callback.result_description,
        payload_hash=digest,
        loan_id=loan_id,
    )
    return {
        'status': 'confirmed',
        'attempt_id': attempt_id,
        'loan_id': str(loan_id),
        'provider_transaction_id': callback.transaction_id,
        'provider_event_key': key,
    }
