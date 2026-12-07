from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin


class WelcomePreviewMiddleware(MiddlewareMixin):
    public_pages = {"landing", "login", "register"}

    def process_view(self, request, view, args, kwargs):
        if not request.user.is_authenticated and request.resolver_match.view_name not in self.public_pages:
            return redirect("landing")
        return None
