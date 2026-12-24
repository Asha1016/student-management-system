from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    FeedbackForm,
    FeedbackReplyForm,
    NotificationForm,
    ResultForm,
    StudentCreateForm,
    StudentEditForm,
)
from .models import (
    Attendance,
    AttendanceReport,
    Course,
    Feedback,
    Notification,
    Result,
    SessionYear,
    StudentProfile,
    Subject,
    User,
)


def _is_admin_or_staff(user):
    return user.role in (User.Role.ADMIN, User.Role.STAFF)


@login_required
def dashboard(request):
    user = request.user
    context = {
        "total_students": StudentProfile.objects.count(),
        "total_courses": Course.objects.count(),
        "total_subjects": Subject.objects.count(),
        "recent_notifications": Notification.objects.filter(
            Q(recipient__isnull=True) | Q(recipient=user)
        ).order_by("-created_at")[:5],
    }

    if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
        profile = user.student_profile
        reports = AttendanceReport.objects.filter(student=profile)
        total_classes = reports.count()
        present_classes = reports.filter(status=True).count()
        context["attendance_pct"] = (
            round((present_classes / total_classes) * 100, 1) if total_classes else 0.0
        )
        context["results"] = Result.objects.filter(student=profile).select_related("subject")

    return render(request, "academics/dashboard.html", context)


@login_required
def student_list(request):
    if not _is_admin_or_staff(request.user):
        messages.error(request, "You do not have permission to view all students.")
        return redirect("dashboard")

    query = request.GET.get("q", "").strip()
    students = StudentProfile.objects.select_related("user", "course", "session_year")
    if query:
        students = students.filter(
            Q(register_no__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(course__name__icontains=query)
        )
    return render(request, "academics/student_list.html", {"students": students, "query": query})


@login_required
def student_create(request):
    if request.user.role != User.Role.ADMIN:
        messages.error(request, "Only Admin (HOD) can register new students.")
        return redirect("student_list")

    form = StudentCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            user = User.objects.create_user(
                username=data["username"],
                password=data["password"],
                first_name=data["first_name"],
                last_name=data["last_name"],
                email=data["email"],
                role=User.Role.STUDENT,
                gender=data["gender"],
                address=data["address"],
            )
            StudentProfile.objects.create(
                user=user,
                register_no=data["register_no"],
                course=data["course"],
                session_year=data["session_year"],
            )
        messages.success(request, "Student registered successfully.")
        return redirect("student_list")

    return render(request, "academics/student_form.html", {"form": form, "title": "Add Student"})


@login_required
def student_edit(request, pk):
    if request.user.role != User.Role.ADMIN:
        messages.error(request, "Only Admin (HOD) can edit students.")
        return redirect("student_list")

    student = get_object_or_404(StudentProfile, pk=pk)
    form = StudentEditForm(request.POST or None, instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Student record updated.")
        return redirect("student_list")

    return render(request, "academics/student_form.html", {"form": form, "title": "Edit Student"})


@login_required
def student_delete(request, pk):
    if request.user.role != User.Role.ADMIN:
        messages.error(request, "Only Admin (HOD) can delete students.")
        return redirect("student_list")

    student = get_object_or_404(StudentProfile, pk=pk)
    if request.method == "POST":
        student.user.delete()
        messages.success(request, "Student removed.")
        return redirect("student_list")
    return redirect("student_list")


@login_required
def attendance_mark(request):
    if not _is_admin_or_staff(request.user):
        messages.error(request, "Only Staff or Admin can mark attendance.")
        return redirect("dashboard")

    subjects = Subject.objects.select_related("course")
    sessions = SessionYear.objects.all()
    students = StudentProfile.objects.none()
    selected_subject_id = request.GET.get("subject") or request.POST.get("subject")
    selected_session_id = request.GET.get("session_year") or request.POST.get("session_year")
    selected_date = request.GET.get("date") or request.POST.get("date")

    if selected_subject_id and selected_session_id:
        subject = get_object_or_404(Subject, pk=selected_subject_id)
        students = StudentProfile.objects.filter(
            course=subject.course, session_year_id=selected_session_id
        ).select_related("user")

    if request.method == "POST" and selected_subject_id and selected_session_id and selected_date:
        with transaction.atomic():
            attendance, _ = Attendance.objects.get_or_create(
                subject_id=selected_subject_id,
                session_year_id=selected_session_id,
                date=selected_date,
            )
            present_ids = {int(x) for x in request.POST.getlist("present_students")}
            for student in students:
                AttendanceReport.objects.update_or_create(
                    attendance=attendance,
                    student=student,
                    defaults={"status": student.pk in present_ids},
                )
        messages.success(request, "Attendance saved.")
        return redirect("attendance_mark")

    return render(
        request,
        "academics/attendance_mark.html",
        {
            "subjects": subjects,
            "sessions": sessions,
            "students": students,
            "selected_subject_id": selected_subject_id,
            "selected_session_id": selected_session_id,
            "selected_date": selected_date,
        },
    )


@login_required
def result_create(request):
    if not _is_admin_or_staff(request.user):
        messages.error(request, "Only Staff or Admin can upload results.")
        return redirect("dashboard")

    form = ResultForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        obj = form.cleaned_data
        Result.objects.update_or_create(
            student=obj["student"],
            subject=obj["subject"],
            defaults={
                "test_marks": obj["test_marks"],
                "exam_marks": obj["exam_marks"],
            },
        )
        messages.success(request, "Result saved.")
        return redirect("result_create")

    return render(request, "academics/result_form.html", {"form": form})


@login_required
def feedback_view(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and "submit_feedback" in request.POST and form.is_valid():
        fb = form.save(commit=False)
        fb.user = request.user
        fb.save()
        messages.success(request, "Feedback submitted.")
        return redirect("feedback")

    if request.method == "POST" and "reply_feedback" in request.POST and request.user.role == User.Role.ADMIN:
        fb = get_object_or_404(Feedback, pk=request.POST.get("feedback_id"))
        reply_form = FeedbackReplyForm(request.POST, instance=fb)
        if reply_form.is_valid():
            reply_form.save()
            messages.success(request, "Reply saved.")
            return redirect("feedback")

    feedbacks = (
        Feedback.objects.select_related("user").order_by("-created_at")
        if request.user.role == User.Role.ADMIN
        else Feedback.objects.filter(user=request.user).order_by("-created_at")
    )
    return render(request, "academics/feedback_list.html", {"form": form, "feedbacks": feedbacks})


@login_required
def notifications_view(request):
    form = NotificationForm(request.POST or None)
    if request.user.role == User.Role.ADMIN and request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Notification sent.")
        return redirect("notifications")

    items = Notification.objects.filter(
        Q(recipient__isnull=True) | Q(recipient=request.user)
    ).order_by("-created_at")
    return render(request, "academics/notifications.html", {"form": form, "notifications": items})