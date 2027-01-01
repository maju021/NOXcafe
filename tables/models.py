import uuid
from django.db import models
from django.db.models import Q
from tenants.models import Branch

class CafeTable(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="tables")
    table_number = models.CharField(max_length=20)
    capacity = models.PositiveSmallIntegerField(default=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ("table_number",)
        constraints = [
            models.UniqueConstraint(fields=("branch", "table_number"), name="uq_table_branch_number"),
            models.CheckConstraint(condition=Q(capacity__gte=1), name="ck_table_capacity_positive"),
        ]

    def __str__(self):
        return f"{self.branch.name} / {self.table_number}"

class TableSession(models.Model):
    table = models.ForeignKey(CafeTable, on_delete=models.PROTECT, related_name="sessions")
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    opened_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="opened_table_sessions")
    closed_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="closed_table_sessions")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("table",), condition=Q(closed_at__isnull=True), name="uq_table_one_open_session"),
        ]
