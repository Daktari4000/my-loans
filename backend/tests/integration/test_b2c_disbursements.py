from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
import sqlite3
import unittest

from app.database.repositories import LendingStore
from app.disbursements.service import process_b2c_callback
from app.lending_portal import LendingPortal
from test_lending_workflow import TestConnection as _TestConnection


class B2CDisbursementTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.create_function('now', 0, lambda: datetime.now(timezone.utc).isoformat())
        self.db.executescript(Path(__file__).with_name('lending_fixture.sql').read_text(encoding='utf-8'))
        self.db.execute("UPDATE loan_pricing_versions SET status = 'approved' WHERE version_code = 'available-engine-2026'")
        self.db.commit()
        self.store = LendingStore(_TestConnection(self.db))
        borrower = self.store.create_profile('B2C-TEST', 'B2C Borrower', '12345678', key='b2c-profile')
        portal = LendingPortal(self.store)
        application = portal.submit_application(
            borrower, 10000, {'mpesa_phone': '0712345678'}, key='b2c-submit'
        )
        portal.review_application(application['id'], 'UNDER_REVIEW', key='b2c-review')
        offer = portal.issue_offer(application['id'], key='b2c-offer')
        portal.accept_offer(offer['id'], key='b2c-accept')
        self.store.record_confirmed_fee(application['id'], Decimal('599.00'), 'B2C-FEE', key='b2c-fee')
        self.application_id = application['id']

    def tearDown(self):
        self.db.close()

    @staticmethod
    def payload(amount=10000):
        return {'Result': {
            'ResultType': 0,
            'ResultCode': 0,
            'ResultDesc': 'The service request is processed successfully.',
            'OriginatorConversationID': 'oc-b2c-1',
            'ConversationID': 'conversation-b2c-1',
            'ResultParameters': {'ResultParameter': [
                {'Key': 'TransactionAmount', 'Value': amount},
                {'Key': 'TransactionID', 'Value': 'B2C-RECEIPT-1'},
            ]},
        }}

    def test_b2c_callback_confirms_once_and_creates_loan_after_provider_result(self):
        with self.db:
            attempt = self.store.create_disbursement_attempt(
                self.application_id, '254712345678', date(2028, 1, 31), key='b2c-attempt'
            )
            self.assertEqual(attempt['status'], 'pending')
            self.assertEqual(attempt['amount_minor'], 1_000_000)
            self.assertTrue(self.store.claim_disbursement_attempt(attempt['id']))
            self.store.attach_disbursement_provider_request(
                attempt['id'], originator_conversation_id='oc-b2c-1',
                conversation_id='conversation-b2c-1', response_code='0',
                response_description='Accepted',
            )
            first = process_b2c_callback(self.store, self.payload())
            second = process_b2c_callback(self.store, self.payload())

        self.assertEqual(first['status'], 'confirmed')
        self.assertEqual(second['status'], 'duplicate')
        self.assertEqual(self.db.execute(
            'SELECT status FROM loan_applications WHERE id = ?', (self.application_id,)
        ).fetchone()[0], 'DISBURSED')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM loans').fetchone()[0], 1)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM disbursement_provider_events').fetchone()[0], 1)

    def test_b2c_callback_amount_mismatch_never_creates_loan(self):
        with self.db:
            attempt = self.store.create_disbursement_attempt(
                self.application_id, '254712345678', date(2028, 1, 31), key='b2c-attempt-mismatch'
            )
            self.store.claim_disbursement_attempt(attempt['id'])
            self.store.attach_disbursement_provider_request(
                attempt['id'], originator_conversation_id='oc-b2c-2',
                conversation_id='conversation-b2c-2', response_code='0',
                response_description='Accepted',
            )
            result = process_b2c_callback(self.store, {
                **self.payload(9999),
                'Result': {**self.payload(9999)['Result'],
                           'OriginatorConversationID': 'oc-b2c-2',
                           'ConversationID': 'conversation-b2c-2'},
            })
        self.assertEqual(result['status'], 'amount_mismatch')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM loans').fetchone()[0], 0)
        self.assertEqual(self.db.execute(
            'SELECT status FROM loan_applications WHERE id = ?', (self.application_id,)
        ).fetchone()[0], 'PROCESSING')


if __name__ == '__main__':
    unittest.main()
