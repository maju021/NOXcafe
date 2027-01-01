from datetime import timedelta
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from tenants.models import Cafe, Branch
from tables.models import CafeTable
from .models import Reservation
from .services import approve_reservation

class ReservationTests(TestCase):
    def setUp(self):
        cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        self.branch = Branch.objects.create(cafe=cafe, name="Main", code="main")
        self.table = CafeTable.objects.create(branch=self.branch, table_number="1", capacity=2)
        start = timezone.now() + timedelta(days=1)
        self.first = Reservation.objects.create(cafe=cafe, branch=self.branch, guest_name="A", guest_phone="09123456789",
            party_size=2, starts_at=start, ends_at=start + timedelta(hours=2))
        self.second = Reservation.objects.create(cafe=cafe, branch=self.branch, guest_name="B", guest_phone="09123456780",
            party_size=2, starts_at=start + timedelta(minutes=30), ends_at=start + timedelta(hours=1))

    def test_overlapping_approved_reservation_is_rejected(self):
        approve_reservation(self.first.pk, self.table.pk)
        with self.assertRaises(ValidationError):
            approve_reservation(self.second.pk, self.table.pk)

    def test_table_capacity_is_enforced(self):
        self.second.party_size = 3
        self.second.save()
        with self.assertRaises(ValidationError):
            approve_reservation(self.second.pk, self.table.pk)
