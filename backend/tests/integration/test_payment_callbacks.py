from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import unittest

from app.database.repositories import LendingStore
from app.lending_portal import LendingPortal
from app.payments.service import process_stk_callback
from test_lending_workflow import TestConnection


class PaymentCallbackTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.create_function('now', 0, lambda: datetime.now(timezone.utc).isoformat())
        self.db.executescript(Path(__file__).with_name('lending_fixture.sql').read_text(encoding='utf-8'))
        self.db.execute("UPDATE loan_pricing_versions SET status = 'approved' WHERE version_code = 'available-engine-2026'")
        self.db.commit()
        self.store = LendingStore(TestConnection(self.db))
        self.borrower = self.store.create_profile('CALLBACK-TEST', 'Callback Borrower', '12345678', key='callback-profile')
        app = LendingPortal(self.store).submit_application(self.borrower, 10000, {}, key='callback-submit')
        LendingPortal(self.store).review_application(app['id'], 'UNDER_REVIEW', key='callback-review')
        offer = LendingPortal(self.store).issue_offer(app['id'], key='callback-offer')
        LendingPortal(self.store).accept_offer(offer['id'], key='callback-accept')
        self.application_id = app['id']
        self.fee_minor = self.store.one(
            'SELECT fee_minor FROM application_quotes WHERE application_id = ?', (self.application_id,)
        )[0]
        with self.db:
            self.payment = self.store.create_pending_payment(
                application_id=self.application_id, purpose='WITHDRAWAL_FEE',
                amount=Decimal(self.fee_minor) / 100, external_reference='HL-FEE-CALLBACK', key='callback-payment',
                request_fingerprint='254712345678',
            )
            self.store.attach_provider_request(self.payment['id'], provider_request_id='checkout-callback')

    def tearDown(self):
        self.db.close()

    def payload(self, *, amount=None, receipt='RECEIPT-1'):
        return {'Body': {'stkCallback': {
            'MerchantRequestID': 'merchant-callback', 'CheckoutRequestID': 'checkout-callback',
            'ResultCode': 0, 'ResultDesc': 'The service request is processed successfully.',
            'CallbackMetadata': {'Item': [
                {'Name': 'Amount', 'Value': amount if amount is not None else self.fee_minor // 100},
                {'Name': 'MpesaReceiptNumber', 'Value': receipt},
                {'Name': 'TransactionDate', 'Value': 20261219010101},
                {'Name': 'PhoneNumber', 'Value': 254712345678},
            ]},
        }}}

    def test_callback_confirms_once_and_replay_is_noop(self):
        with self.db:
            first = process_stk_callback(self.store, self.payload())
            second = process_stk_callback(self.store, self.payload())
        self.assertEqual(first['status'], 'confirmed')
        self.assertEqual(second['status'], 'duplicate')
        self.assertEqual(self.store.one('SELECT payment_status FROM payment_records WHERE id = ?', (self.payment['id'],))[0], 'confirmed')
        self.assertEqual(self.store.one('SELECT status FROM loan_applications WHERE id = ?', (self.application_id,))[0], 'PROCESSING')
        self.assertEqual(self.store.one('SELECT COUNT(*) FROM payment_provider_events')[0], 1)

    def test_amount_mismatch_never_confirms(self):
        with self.db:
            result = process_stk_callback(self.store, self.payload(amount=(self.fee_minor // 100) + 1))
        self.assertEqual(result['status'], 'amount_mismatch')
        self.assertEqual(self.store.one('SELECT payment_status FROM payment_records WHERE id = ?', (self.payment['id'],))[0], 'pending')
        self.assertEqual(self.store.one('SELECT status FROM loan_applications WHERE id = ?', (self.application_id,))[0], 'FEE_PAYMENT_PENDING')

    def test_provider_call_has_one_server_side_claim(self):
        payment = self.store.create_pending_payment(
            application_id=self.application_id, purpose='WITHDRAWAL_FEE',
            amount=Decimal(self.fee_minor) / 100, external_reference='HL-FEE-CLAIM', key='claim-payment',
            request_fingerprint='254712345678',
        )
        with self.db:
            self.assertTrue(self.store.claim_payment_initiation(payment['id']))
            duplicate = self.store.create_pending_payment(
                application_id=self.application_id, purpose='WITHDRAWAL_FEE',
                amount=Decimal(self.fee_minor) / 100, external_reference='HL-FEE-CLAIM', key='claim-payment',
                request_fingerprint='254712345678',
            )
            self.assertFalse(self.store.claim_payment_initiation(duplicate['id']))


if __name__ == '__main__':
    unittest.main()
