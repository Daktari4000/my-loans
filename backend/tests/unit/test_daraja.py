import base64
import json
import unittest

from app.config import Settings
from app.daraja.callbacks import parse_stk_callback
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


if __name__ == '__main__':
    unittest.main()
