from django.test import TestCase
from django.core.exceptions import ValidationError
from tenants.models import Cafe
from customers.services import get_or_create_customer
from .models import SMSOutbox
from .services import queue_customer_sms, dispatch_sms

class FakeSMSProvider:
    def send(self, phone, message):
        return "fake-provider-001"

class NotificationTests(TestCase):
    def setUp(self):
        cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        self.customer = get_or_create_customer(cafe, "09123456789", "Guest")

    def test_sms_requires_customer_consent(self):
        with self.assertRaises(ValidationError):
            queue_customer_sms(customer=self.customer, body="Your order is ready", idempotency_key="sms-1")

    def test_sms_is_queued_and_sent_by_provider_adapter(self):
        self.customer.sms_consent = True
        self.customer.save()
        delivery, created = queue_customer_sms(customer=self.customer, body="Your order is ready", idempotency_key="sms-2")
        self.assertTrue(created)
        sent = dispatch_sms(delivery.pk, FakeSMSProvider())
        self.assertEqual(sent.status, SMSOutbox.Status.SENT)
        self.assertEqual(sent.provider_reference, "fake-provider-001")
