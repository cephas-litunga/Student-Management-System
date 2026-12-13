from django import forms
from .models import StudentProfile, LecturerProfile

class CAForm(forms.Form):
    test1_total = forms.FloatField(min_value=1)
    test1_score = forms.FloatField(min_value=0)
    test2_total = forms.FloatField(min_value=1)
    test2_score = forms.FloatField(min_value=0)
    assignment_score = forms.FloatField(min_value=0, max_value=100)

    def __init__(self, *args, has_assignment=False, **kwargs):
        super().__init__(*args, **kwargs)
        if not has_assignment:
            del self.fields["assignment_score"]

    def clean(self):
        data = super().clean()
        for n in ("1", "2"):
            total = data.get(f"test{n}_total")
            score = data.get(f"test{n}_score")
            if total is not None and score is not None and score > total:
                self.add_error(f"test{n}_score", f"Test {n} score cannot exceed total.")
        return data

class FinalExamForm(forms.Form):
    exam_score = forms.FloatField(min_value=0, max_value=100)

class StudentContactForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ["phone_number"]

class LecturerContactForm(forms.ModelForm):
    class Meta:
        model = LecturerProfile
        fields = ["phone_number"]