from django import forms

from administration.models import LeaveType


class LeaveRequestForm(forms.Form):
    leave_type = forms.ModelChoiceField(queryset=LeaveType.objects.filter(is_active=True))
    start_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    end_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    reason = forms.CharField(widget=forms.Textarea, max_length=500)
