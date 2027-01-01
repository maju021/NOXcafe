from django.test import TestCase
from django.db import IntegrityError, transaction
from tenants.models import Cafe, Branch
from .models import CafeTable, TableSession

class TableTests(TestCase):
    def setUp(self):
        cafe = Cafe.objects.create(name="Cafe", slug="cafe")
        branch = Branch.objects.create(cafe=cafe, name="Main", code="main")
        self.table = CafeTable.objects.create(branch=branch, table_number="1", capacity=4)

    def test_only_one_open_session_per_table(self):
        TableSession.objects.create(table=self.table)
        with self.assertRaises(IntegrityError), transaction.atomic():
            TableSession.objects.create(table=self.table)
