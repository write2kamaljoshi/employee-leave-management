from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .helpers import current_employee


@login_required
def home(request):
    groups = list(request.user.groups.values_list("name", flat=True))
    context = {
        "employee": current_employee(request.user),
        "groups": groups,
        "is_manager": "MANAGER" in groups,
        "is_hr": "HR" in groups,
        "is_sysadmin": "SYSADMIN" in groups,
    }
    return render(request, "accounts/home.html", context)
