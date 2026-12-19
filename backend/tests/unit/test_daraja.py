import base64
import json
import unittest

from app.config import Settings
from app.daraja.callbacks import parse_b2c_callback, parse_stk_callback
from app.daraja.client import DarajaClient, normalize_msisdn


class DarajaTests(unittest.TestCase):
    def test_phone_normalization_and_rejection(self):
        self.assertEqual(normalize_msisdn('+254 712 345 678'), '254712345678')
        self.assertEqual(normalize_msisdn('0712345678'), '254712345678')
        with self.assertRaises(ValueError):
            normalize_msisdn('254812345678')

    def test_stk_callback_requires_success_metadata(self):
        callback = parse_stk_callback({
            'Body': {'stkCallback': {
                'MerchantRequestID': 'merchant-1', 'CheckoutRequestID': 'checkout-1',
                'ResultCode': 0, 'ResultDesc': 'Success',
                'CallbackMetadata': {'Item': [
                    {'Name': 'Amount', 'Value': 199},
                    {'Name': 'MpesaReceiptNumber', 'Value': 'ABC123'},
                    {'Name': 'PhoneNumber', 'Value': 254712345678},
                ]},
            }}
        })
        self.assertTrue(callback.successful)
        self.assertEqual(callback.amount_minor, 19900)
        with self.assertRaises(ValueError):
            parse_stk_callback({'Body': {'stkCallback': {
                'MerchantRequestID': 'merchant-1', 'CheckoutRequestID': 'checkout-1',
                'ResultCode': 0, 'ResultDesc': 'Success',
            }}})

    def test_client_uses_server_credentials_and_does_not_call_success_paid(self):
        calls = []
        settings = Settings(
            daraja_base_url='https://sandbox.safaricom.co.ke', daraja_environment='sandbox',
            daraja_consumer_key='consumer', daraja_consumer_secret='secret',
            daraja_shortcode='174379', daraja_passkey='passkey',
            daraja_stk_callback_url='https://api.example.test/api/v1/daraja/callback/stk',
        )

        def transport(method, url, headers, body, timeout):
            calls.append((method, url, headers, json.loads(body.decode()) if body else None))
            if method == 'GET':
                return 200, b'{"access_token":"server-token"}'
            return 200, b'{"ResponseCode":"0","ResponseDescription":"Accepted","MerchantRequestID":"m-1","CheckoutRequestID":"c-1"}'

        result = DarajaClient(settings, transport).initiate_stk_push(
            amount_minor=19900, phone_number='0712345678', account_reference='HL-ABC123',
            transaction_description='Loan fee',
        )
        self.assertEqual(result.checkout_request_id, 'c-1')
        self.assertEqual(calls[0][2]['Authorization'], 'Basic ' + base64.b64encode(b'consumer:secret').decode())
        self.assertEqual(calls[1][2]['Authorization'], 'Bearer server-token')
        self.assertEqual(calls[1][3]['Amount'], 199)
        self.assertEqual(calls[1][3]['PhoneNumber'], 254712345678)

    def test_b2c_client_submits_server_side_credentials_and_payout_payload(self):
        calls = []
        settings = Settings(
            daraja_base_url='https://sandbox.safaricom.co.ke', daraja_environment='sandbox',
            daraja_consumer_key='consumer', daraja_consumer_secret='secret',
            daraja_shortcode='600000', daraja_initiator_name='initiator',
            daraja_security_credential='credential',
            daraja_b2c_result_url='https://api.example.test/api/v1/daraja/callback/b2c',
            daraja_b2c_timeout_url='https://api.example.test/api/v1/daraja/callback/b2c-timeout',
        )

        def transport(method, url, headers, body, timeout):
            payload = json.loads(body.decode()) if body else None
            calls.append((method, url, headers, payload))
            if method == 'GET':
                return 200, b'{"access_token":"server-token"}'
            return 200, b'{"ResponseCode":"0","ResponseDescription":"Accepted","OriginatorConversationID":"oc-1","ConversationID":"c-1"}'

        result = DarajaClient(settings, transport).initiate_b2c_payment(
            amount_minor=100000, phone_number='0712345678',
        )
        self.assertEqual(result.conversation_id, 'c-1')
        self.assertEqual(calls[1][2]['Authorization'], 'Bearer server-token')
        self.assertEqual(calls[1][3]['CommandID'], 'BusinessPayment')
        self.assertEqual(calls[1][3]['Amount'], 1000)
        self.assertEqual(calls[1][3]['PartyB'], 254712345678)
        self.assertEqual(calls[1][3]['SecurityCredential'], 'credential')

    def test_b2c_callback_requires_transaction_and_parses_amount(self):
        callback = parse_b2c_callback({
            'Result': {
                'ResultType': 0, 'ResultCode': 0,
                'ResultDesc': 'The service request is processed successfully.',
                'OriginatorConversationID': 'oc-1', 'ConversationID': 'c-1',
                'ResultParameters': {'ResultParameter': [
                    {'Key': 'TransactionAmount', 'Value': 1000},
                    {'Key': 'TransactionID', 'Value': 'ABC123'},
                ]},
            }
        })
        self.assertTrue(callback.successful)
        self.assertEqual(callback.amount_minor, 100000)
        self.assertEqual(callback.transaction_id, 'ABC123')

        failed = parse_b2c_callback({
            'Result': {
                'ResultCode': 1032, 'ResultDesc': 'Request cancelled by user',
                'OriginatorConversationID': 'oc-1', 'ConversationID': 'c-1',
            }
        })
        self.assertFalse(failed.successful)


if __name__ == '__main__':
    unittest.main()
