"""Notification recording and provider boundary.

Application transitions are the source of truth. Delivery providers are
optional and must report a real delivery result; this module never invents an
SMS/email success merely because an event was recorded.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class DeliveryResult:
    delivered: bool
    provider_reference: str | None = None
    reason: str | None = None


class NotificationProvider(Protocol):
    def send(self, *, destination: str, subject: str, body: str) -> DeliveryResult: ...


class NoopNotificationProvider:
    def send(self, *, destination: str, subject: str, body: str) -> DeliveryResult:
        return DeliveryResult(False, reason='No notification provider is configured')


def record_notification(store, application_id, event_type):
    if not isinstance(event_type, str) or not event_type.strip() or len(event_type) > 80:
        raise ValueError('A notification event type is required')
    notification_id = str(__import__('uuid').uuid4())
    store.execute(
        "INSERT INTO public.notifications (id, application_id, event_type) VALUES (%s,%s,%s)",
        (notification_id, application_id, event_type.strip()),
    )
    return notification_id
