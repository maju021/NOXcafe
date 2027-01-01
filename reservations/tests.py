from datetime import timedelta, time
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.utils import timezone
from tenants.models import Cafe, Branch
from tables.models import CafeTable
from .models import Reservation, BusinessHours, BusinessClosure
from .services import approve_reservation, create_reservation

class ReservationTests(TestCase):
    def setUp(self):
        self.cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        self.branch = Branch.objects.create(cafe=self.cafe, name="Main", code="main")
        self.table = CafeTable.objects.create(branch=self.branch, table_number="1", capacity=2)
        start = timezone.now() + timedelta(days=1)
        self.first = Reservation.objects.create(cafe=self.cafe, branch=self.branch, guest_name="A", guest_phone="09123456789",
            party_size=2, starts_at=start, ends_at=start + timedelta(hours=2))
        self.second = Reservation.objects.create(cafe=self.cafe, branch=self.branch, guest_name="B", guest_phone="09123456780",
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

    def test_public_request_requires_business_hours(self):
        start = timezone.now() + timedelta(days=2)
        BusinessHours.objects.create(branch=self.branch, weekday=timezone.localtime(start).weekday(),
                                     opens_at=time(0, 0), closes_at=time(23, 59))
        reservation = create_reservation(cafe=self.cafe, branch_id=self.branch.pk, guest_name="Guest",
            guest_phone="09123456789", party_size=2, starts_at=start, ends_at=start + timedelta(hours=1))
        self.assertEqual(reservation.status, Reservation.Status.PENDING)

    def test_closed_date_rejects_reservation(self):
        start = timezone.now() + timedelta(days=3)
        BusinessHours.objects.create(branch=self.branch, weekday=timezone.localtime(start).weekday(),
                                     opens_at=time(0, 0), closes_at=time(23, 59))
        BusinessClosure.objects.create(branch=self.branch, date=timezone.localtime(start).date(), reason="تعطیل")
        with self.assertRaises(ValidationError):
            create_reservation(cafe=self.cafe, branch_id=self.branch.pk, guest_name="Guest",
                guest_phone="09123456789", party_size=2, starts_at=start, ends_at=start + timedelta(hours=1))
