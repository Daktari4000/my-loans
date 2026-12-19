"""Small, dependency-light Daraja client.

The client owns provider authentication and request construction.  It never
logs credentials or treats an accepted STK request as a completed payment;
completion is established only by the callback/reconciliation boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import base64
import json
import time
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.config import Settings, get_settings


class DarajaError(RuntimeError):
    """A safe provider error that is suitable for an API boundary."""

    def __init__(self, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


@dataclass(frozen=True)
class DarajaStkResult:
    merchant_request_id: str
    checkout_request_id: str
    response_code: str
    response_description: str


@dataclass(frozen=True)
class DarajaStatusResult:
    response_code: str
    response_description: str
    result_code: str | None = None
    result_description: str | None = None


@dataclass(frozen=True)
class DarajaB2CResult:
    originator_conversation_id: str
    conversation_id: str
    response_code: str
    response_description: str


def normalize_msisdn(value: str) -> str:
    """Normalize Kenyan mobile input to Daraja's 2547XXXXXXXX format."""
    digits = ''.join(ch for ch in str(value).strip() if ch.isdigit())
    if digits.startswith('00'):
        digits = digits[2:]
    if digits.startswith('0') and len(digits) == 10:
        digits = '254' + digits[1:]
    elif digits.startswith('7') or digits.startswith('1'):
        if len(digits) == 9:
            digits = '254' + digits
    if len(digits) != 12 or not digits.startswith('254') or digits[3] not in {'1', '7'}:
        raise ValueError('A valid Kenyan mobile number is required')
    return digits


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')


class DarajaClient:
    def __init__(self, settings: Settings | None = None,
                 transport: Callable | None = None):
        self.settings = settings or get_settings()
        self.transport = transport or self._default_transport
        self._token: str | None = None
        self._token_expires_at = 0.0

    def _base_url(self) -> str:
        allowed_hosts = {'https://sandbox.safaricom.co.ke', 'https://api.safaricom.co.ke'}
        explicit = self.settings.daraja_base_url.strip().rstrip('/')
        if explicit and explicit not in allowed_hosts:
            raise DarajaError('Daraja base URL is not allow-listed')
        try:
            return self.settings.resolved_daraja_base_url
        except ValueError as exc:
            raise DarajaError(str(exc)) from exc

    def _require(self, *values: str) -> None:
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise DarajaError('Daraja payment configuration is incomplete')

    @staticmethod
    def _default_transport(method: str, url: str, headers: dict[str, str], body: bytes,
                           timeout: float) -> tuple[int, bytes]:
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=timeout) as response:  # nosec B310 - URL is allow-listed below
                return response.status, response.read()
        except HTTPError as exc:
            return exc.code, exc.read()
        except URLError as exc:
            raise DarajaError('Safaricom is temporarily unavailable', retryable=True) from exc

    def _json_request(self, method: str, path: str, headers: dict[str, str], payload: dict,
                      *, timeout: float = 10) -> dict:
        try:
            status, body = self.transport(
                method, self._base_url() + path,
                {'Accept': 'application/json', 'Content-Type': 'application/json', **headers},
                json.dumps(payload, separators=(',', ':')).encode('utf-8'), timeout,
            )
        except DarajaError:
            raise
        except Exception as exc:  # provider boundary must never expose transport internals
            raise DarajaError('Safaricom is temporarily unavailable', retryable=True) from exc
        try:
            data = json.loads(body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DarajaError('Safaricom returned an invalid response', retryable=status >= 500) from exc
        if not isinstance(data, dict):
            raise DarajaError('Safaricom returned an invalid response', retryable=status >= 500)
        if status >= 500:
            raise DarajaError('Safaricom is temporarily unavailable', retryable=True)
        return data

    def access_token(self) -> str:
        if self._token and time.time() < self._token_expires_at - 30:
            return self._token
        self._require(self.settings.daraja_consumer_key, self.settings.daraja_consumer_secret)
        credentials = base64.b64encode(
            f'{self.settings.daraja_consumer_key}:{self.settings.daraja_consumer_secret}'.encode()
        ).decode()
        try:
            status, body = self.transport(
                'GET', self._base_url() + '/oauth/v1/generate?grant_type=client_credentials',
                {'Accept': 'application/json', 'Authorization': f'Basic {credentials}'}, b'', 10,
            )
        except DarajaError:
            raise
        except Exception as exc:
            raise DarajaError('Safaricom authentication is temporarily unavailable', retryable=True) from exc
        try:
            data = json.loads(body.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DarajaError('Safaricom authentication returned an invalid response', retryable=status >= 500) from exc
        token = data.get('access_token') if isinstance(data, dict) else None
        if status >= 400 or not isinstance(token, str) or not token:
            raise DarajaError('Safaricom authentication failed', retryable=status >= 500)
        self._token = token
        try:
            lifetime = int(data.get('expires_in', 300))
        except (TypeError, ValueError):
            lifetime = 300
        self._token_expires_at = time.time() + max(lifetime, 60)
        return token

    def initiate_stk_push(self, *, amount_minor: int, phone_number: str,
                          account_reference: str, transaction_description: str) -> DarajaStkResult:
        self._require(self.settings.daraja_shortcode, self.settings.daraja_passkey,
                      self.settings.daraja_stk_callback_url)
        if amount_minor <= 0 or amount_minor % 100:
            raise DarajaError('Daraja requires a positive whole-KSh amount')
        if not account_reference.strip() or len(account_reference) > 12:
            raise DarajaError('The payment reference is invalid')
        phone = normalize_msisdn(phone_number)
        stamp = _timestamp()
        password = base64.b64encode(
            f'{self.settings.daraja_shortcode}{self.settings.daraja_passkey}{stamp}'.encode()
        ).decode()
        payload = {
            'BusinessShortCode': int(self.settings.daraja_shortcode),
            'Password': password,
            'Timestamp': stamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': amount_minor // 100,
            'PartyA': int(phone),
            'PartyB': int(self.settings.daraja_shortcode),
            'PhoneNumber': int(phone),
            'CallBackURL': self.settings.daraja_stk_callback_url,
            'AccountReference': account_reference.strip(),
            'TransactionDesc': transaction_description.strip()[:13] or 'Loan payment',
        }
        response = self._json_request(
            'POST', '/mpesa/stkpush/v1/processrequest',
            {'Authorization': f'Bearer {self.access_token()}'}, payload,
        )
        if str(response.get('ResponseCode', '')) != '0':
            raise DarajaError(str(response.get('errorMessage') or response.get('ResponseDescription') or 'STK request rejected'))
        merchant = response.get('MerchantRequestID')
        checkout = response.get('CheckoutRequestID')
        if not isinstance(merchant, str) or not isinstance(checkout, str) or not merchant or not checkout:
            raise DarajaError('Safaricom returned an incomplete STK response', retryable=True)
        return DarajaStkResult(
            merchant_request_id=merchant,
            checkout_request_id=checkout,
            response_code=str(response.get('ResponseCode')),
            response_description=str(response.get('ResponseDescription') or ''),
        )

    def query_stk_status(self, *, checkout_request_id: str) -> DarajaStatusResult:
        self._require(self.settings.daraja_shortcode, self.settings.daraja_passkey)
        if not checkout_request_id.strip():
            raise DarajaError('A checkout request identifier is required')
        stamp = _timestamp()
        password = base64.b64encode(
            f'{self.settings.daraja_shortcode}{self.settings.daraja_passkey}{stamp}'.encode()
        ).decode()
        response = self._json_request(
            'POST', '/mpesa/stkpushquery/v1/query',
            {'Authorization': f'Bearer {self.access_token()}'},
            {'BusinessShortCode': int(self.settings.daraja_shortcode), 'Password': password,
             'Timestamp': stamp, 'CheckoutRequestID': checkout_request_id},
        )
        return DarajaStatusResult(
            response_code=str(response.get('ResponseCode') or ''),
            response_description=str(response.get('ResponseDescription') or response.get('errorMessage') or ''),
            result_code=str(response.get('ResultCode')) if response.get('ResultCode') is not None else None,
            result_description=str(response.get('ResultDesc')) if response.get('ResultDesc') is not None else None,
        )

    def initiate_b2c_payment(self, *, amount_minor: int, phone_number: str,
                             transaction_description: str = 'Loan disbursement',
                             occasion: str = 'Loan disbursement') -> DarajaB2CResult:
        """Submit a B2C payout request without treating acceptance as settlement.

        The provider callback remains the only trusted boundary for marking a
        disbursement confirmed.  Initiator credentials and the security
        credential are read only on the server and are never returned or logged.
        """
        self._require(
            self.settings.daraja_shortcode,
            self.settings.daraja_initiator_name,
            self.settings.daraja_security_credential,
            self.settings.daraja_b2c_result_url,
            self.settings.daraja_b2c_timeout_url,
        )
        if amount_minor <= 0 or amount_minor % 100:
            raise DarajaError('Daraja requires a positive whole-KSh amount')
        phone = normalize_msisdn(phone_number)
        description = transaction_description.strip()[:100] or 'Loan disbursement'
        occasion = occasion.strip()[:100] or 'Loan disbursement'
        payload = {
            'InitiatorName': self.settings.daraja_initiator_name,
            'SecurityCredential': self.settings.daraja_security_credential,
            'CommandID': 'BusinessPayment',
            'Amount': amount_minor // 100,
            'PartyA': int(self.settings.daraja_shortcode),
            'PartyB': int(phone),
            'Remarks': description,
            'QueueTimeOutURL': self.settings.daraja_b2c_timeout_url,
            'ResultURL': self.settings.daraja_b2c_result_url,
            'Occasion': occasion,
        }
        response = self._json_request(
            'POST', '/mpesa/b2c/v1/paymentrequest',
            {'Authorization': f'Bearer {self.access_token()}'}, payload,
        )
        response_code = str(response.get('ResponseCode') or '')
        if response_code != '0':
            raise DarajaError(str(response.get('errorMessage') or response.get('ResponseDescription') or 'B2C request rejected'))
        originator = response.get('OriginatorConversationID')
        conversation = response.get('ConversationID')
        if not isinstance(originator, str) or not originator.strip() or not isinstance(conversation, str) or not conversation.strip():
            raise DarajaError('Safaricom returned an incomplete B2C response', retryable=True)
        return DarajaB2CResult(
            originator_conversation_id=originator.strip(),
            conversation_id=conversation.strip(),
            response_code=response_code,
            response_description=str(response.get('ResponseDescription') or ''),
        )


def get_daraja_client() -> DarajaClient:
    return DarajaClient()
