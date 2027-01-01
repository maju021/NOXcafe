from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from tenants.models import CafeMembership

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"
    login_url = "login"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["memberships"] = CafeMembership.objects.filter(
            user=self.request.user,
            status=CafeMembership.Status.ACTIVE,
            cafe__status="active",
        ).select_related("cafe", "role").order_by("cafe__name")
        return context
