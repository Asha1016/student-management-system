from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Attendance,
    AttendanceReport,
    Course,
    Feedback,
    Notification,
    Result,
    SessionYear,
    StaffProfile,
    StudentProfile,
    Subject,
    User,
)

admin.site.register(User, UserAdmin)
admin.site.register([
    SessionYear,
    Course,
    StaffProfile,
    Subject,
    StudentProfile,
    Attendance,
    AttendanceReport,
    Result,
    Feedback,
    Notification,
])