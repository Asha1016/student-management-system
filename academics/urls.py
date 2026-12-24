from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_create, name="student_create"),
    path("students/<int:pk>/edit/", views.student_edit, name="student_edit"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    path("attendance/", views.attendance_mark, name="attendance_mark"),
    path("results/add/", views.result_create, name="result_create"),
    path("feedback/", views.feedback_view, name="feedback"),
    path("notifications/", views.notifications_view, name="notifications"),
]