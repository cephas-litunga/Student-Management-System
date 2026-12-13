from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy

class ChangePasswordView(SuccessMessageMixin, PasswordChangeView):
    template_name = "password_change.html"
    success_url = reverse_lazy("dashboard")
    success_message = "Your password has been changed."