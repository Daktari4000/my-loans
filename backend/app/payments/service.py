"""Payment orchestration between provider callbacks and the lending store."""

from app.daraja.callbacks import StkCallback, event_key, parse_stk_callback, payload_sha256


def process_stk_callback(store, payload: dict) -> dict:
    """Process one callback transactionally; provider delivery is at-least-once."""
    callback = parse_stk_callback(payload)
    digest = payload_sha256(payload)
    key = event_key(callback)
    payment = store.execute(
        "SELECT id, loan_id, application_id, purpose, amount_minor, payment_status, provider_request_id "
        "FROM public.payment_records WHERE provider = 'SAFARICOM_MPESA' AND provider_request_id = %s FOR UPDATE",
        (callback.checkout_request_id,),
    ).fetchone()
    payment_id = str(payment[0]) if payment else None
    receipt_owner = None
    if callback.receipt:
        receipt_row = store.execute(
            "SELECT id FROM public.payment_records WHERE provider = 'SAFARICOM_MPESA' "
            "AND provider_transaction_id = %s", (callback.receipt,),
        ).fetchone()
        receipt_owner = str(receipt_row[0]) if receipt_row else None
    valid_match = bool(
        payment and callback.successful and callback.amount_minor == payment[4]
        and (receipt_owner is None or receipt_owner == payment_id)
    )
    inserted = store.record_provider_event(
        provider_event_key=key, payment_id=payment_id, payload_hash=digest,
        processing_status='processed' if valid_match else 'rejected',
    )
    if not inserted:
        return {'status': 'duplicate', 'payment_id': payment_id, 'provider_event_key': key}
    if not payment:
        return {'status': 'unmatched', 'payment_id': None, 'provider_event_key': key}
    if not callback.successful:
        store.mark_provider_payment_failed(payment_id, digest)
        return {'status': 'failed', 'payment_id': payment_id, 'provider_event_key': key}
    if callback.amount_minor != payment[4]:
        store.mark_provider_payment_rejected(payment_id, digest)
        return {'status': 'amount_mismatch', 'payment_id': payment_id, 'provider_event_key': key}
    if receipt_owner and receipt_owner != payment_id:
        store.mark_provider_payment_rejected(payment_id, digest)
        return {'status': 'receipt_reused', 'payment_id': payment_id, 'provider_event_key': key}
    if payment[5] == 'confirmed':
        return {'status': 'duplicate', 'payment_id': payment_id, 'provider_event_key': key}
    store.confirm_provider_payment(
        payment_id, callback.receipt, callback.amount_minor, digest,
    )
    return {'status': 'confirmed', 'payment_id': payment_id, 'provider_event_key': key}
