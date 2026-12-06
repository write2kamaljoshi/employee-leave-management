import datetime

from .models import SystemSetting

CURRENT_LEAVE_YEAR_KEY = "CURRENT_LEAVE_YEAR"


def current_leave_year():
    """FR-013 / DA-02: the single configured leave year for Version 1 (BR-019)."""
    try:
        return int(SystemSetting.objects.get(key=CURRENT_LEAVE_YEAR_KEY).value)
    except SystemSetting.DoesNotExist:
        return datetime.date.today().year
