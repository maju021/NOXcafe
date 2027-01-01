from django.core.exceptions import PermissionDenied
from .models import CafeMembership

def require_active_membership(user, cafe, permission=None):
    """Return active membership or reject; superusers are not tenant members by default."""
    if not user or not user.is_authenticated or cafe is None:
        raise PermissionDenied("دسترسی به این کافه مجاز نیست.")
    membership = CafeMembership.objects.select_related("role", "cafe").filter(
        user=user, cafe=cafe, status=CafeMembership.Status.ACTIVE, cafe__status="active"
    ).first()
    if membership is None:
        raise PermissionDenied("عضویت فعال در این کافه وجود ندارد.")
    if permission and permission not in membership.role.permissions:
        raise PermissionDenied("مجوز انجام این عملیات را ندارید.")
    return membership
