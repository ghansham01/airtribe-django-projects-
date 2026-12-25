from rest_framework.permissions import BasePermission

from .models import Company


class IsAdminUser(BasePermission):
    """Allow only authenticated users whose Company role is admin.

    Unauthenticated requests are rejected by JWT authentication before this
    permission runs, which produces HTTP 401. Authenticated clients and users
    without a Company profile receive HTTP 403.
    """

    message = "Admin access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return False

        try:
            company = user.company
        except Company.DoesNotExist:
            return False

        return company.role == Company.Role.ADMIN
