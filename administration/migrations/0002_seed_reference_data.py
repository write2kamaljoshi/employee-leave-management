from django.db import migrations

LEAVE_TYPES = [
    {"code": "ANNUAL", "name": "Annual Leave", "annual_entitlement_days": 20, "requires_balance": True},
    {"code": "SICK", "name": "Sick Leave", "annual_entitlement_days": 10, "requires_balance": True},
    {"code": "CASUAL", "name": "Casual Leave", "annual_entitlement_days": 5, "requires_balance": True},
    {"code": "UNPAID", "name": "Unpaid Leave", "annual_entitlement_days": 0, "requires_balance": False},
]

GROUPS = ["EMPLOYEE", "MANAGER", "HR", "SYSADMIN"]


def seed(apps, schema_editor):
    LeaveType = apps.get_model("administration", "LeaveType")
    for data in LEAVE_TYPES:
        LeaveType.objects.get_or_create(code=data["code"], defaults=data)

    Group = apps.get_model("auth", "Group")
    for name in GROUPS:
        Group.objects.get_or_create(name=name)


def unseed(apps, schema_editor):
    LeaveType = apps.get_model("administration", "LeaveType")
    LeaveType.objects.filter(code__in=[d["code"] for d in LEAVE_TYPES]).delete()

    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=GROUPS).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("administration", "0001_initial"),
        ("auth", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
