import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Cafe(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        ACTIVE = "active", "فعال"
        SUSPENDED = "suspended", "تعلیق‌شده"
        REJECTED = "rejected", "ردشده"

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=70, unique=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    phone = models.CharField(max_length=20, blank=True)
    timezone = models.CharField(max_length=64, default="Asia/Tehran")
    address = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Branch(TimeStampedModel):
    cafe = models.ForeignKey(Cafe, on_delete=models.PROTECT, related_name="branches")
    name = models.CharField(max_length=120)
    code = models.SlugField(max_length=40)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("cafe", "code"), name="uq_branch_cafe_code"),
        ]
        indexes = [models.Index(fields=("cafe", "is_active"))]

    def __str__(self):
        return f"{self.cafe.name} / {self.name}"


class TenantDomain(TimeStampedModel):
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="domains")
    hostname = models.CharField(max_length=253, unique=True)
    is_primary = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        self.hostname = self.hostname.strip().lower().rstrip(".")
        super().save(*args, **kwargs)

    def __str__(self):
        return self.hostname


class Role(TimeStampedModel):
    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField(max_length=80)
    code = models.SlugField(max_length=50)
    permissions = models.JSONField(default=list, blank=True)
    is_system = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("cafe", "code"), name="uq_role_cafe_code"),
        ]

    def __str__(self):
        return f"{self.cafe.name}: {self.name}"


class CafeMembership(TimeStampedModel):
    class Status(models.TextChoices):
        INVITED = "invited", "دعوت‌شده"
        ACTIVE = "active", "فعال"
        DISABLED = "disabled", "غیرفعال"

    cafe = models.ForeignKey(Cafe, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cafe_memberships")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="memberships")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.INVITED)
    branches = models.ManyToManyField(Branch, blank=True, related_name="memberships")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("cafe", "user"), name="uq_membership_cafe_user"),
        ]
        indexes = [models.Index(fields=("user", "status"))]

    def __str__(self):
        return f"{self.user} @ {self.cafe}"
