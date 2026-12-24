from django import forms
from .models import Course, Feedback, Notification, Result, SessionYear, StudentProfile, Subject, User


class StudentCreateForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    register_no = forms.CharField(max_length=32)
    course = forms.ModelChoiceField(queryset=Course.objects.all())
    session_year = forms.ModelChoiceField(queryset=SessionYear.objects.all())
    gender = forms.CharField(max_length=16, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)


class StudentEditForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = ["register_no", "course", "session_year"]


class ResultForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = ["student", "subject", "test_marks", "exam_marks"]


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["message"]


class FeedbackReplyForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ["reply"]


class NotificationForm(forms.ModelForm):
    class Meta:
        model = Notification
        fields = ["recipient", "title", "message"]