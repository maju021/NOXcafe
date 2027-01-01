from django.utils.deprecation import MiddlewareMixin
from .models import TenantDomain


class TenantResolutionMiddleware(MiddlewareMixin):
    """Resolve a verified tenant from the request hostname.

    Unmapped hosts deliberately produce request.cafe = None. Views/services must
    explicitly require a tenant before reading or writing tenant-owned records.
    """

    def process_request(self, request):
        host = request.get_host().split(":", 1)[0].strip(".").lower()
        request.cafe = None
        if not host:
            return None
        try:
            domain = (
                TenantDomain.objects.select_related("cafe")
                .get(hostname=host, is_verified=True, cafe__status="active")
            )
        except TenantDomain.DoesNotExist:
            return None
        request.cafe = domain.cafe
        return None
