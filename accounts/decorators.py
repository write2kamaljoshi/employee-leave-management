from functools import wraps

from django.core.exceptions import PermissionDenied


def role_required(*group_names):
    """View decorator: FR-004. Union-of-groups check (§8.1 multi-role resolution)."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.groups.filter(name__in=group_names).exists():
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator
