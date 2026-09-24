def current_employee(user):
    """Returns the Employee profile for a logged-in user, or None (FR-003)."""
    return getattr(user, "employee", None)
