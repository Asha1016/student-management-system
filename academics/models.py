from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin (HOD)"
        STAFF = "STAFF", "Staff"
        STUDENT = "STUDENT", "Student"

    role = models.CharField(max_length=16, choices=Role.choices, default=Role.STUDENT)
    gender = models.CharField(max_length=16, blank=True)
    address = models.TextField(blank=True)
    profile_pic = models.ImageField(upload_to="profiles/", blank=True, null=True)


class SessionYear(models.Model):
    start_year = models.DateField()
    end_year = models.DateField()

    def __str__(self):
        return f"{self.start_year.year} - {self.end_year.year}"


class Course(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=24, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.code} - {self.name}"


class StaffProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="staff_profile")
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True)
    designation = models.CharField(max_length=100, default="Assistant Professor")

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Subject(models.Model):
    name = models.CharField(max_length=120)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="subjects")
    staff = models.ForeignKey(
        StaffProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="subjects"
    )

    class Meta:
        unique_together = ("name", "course")

    def __str__(self):
        return f"{self.name} ({self.course.code})"


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    register_no = models.CharField(max_length=32, unique=True)
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="students")
    session_year = models.ForeignKey(
        SessionYear, on_delete=models.PROTECT, related_name="students"
    )

    def __str__(self):
        return f"{self.register_no} - {self.user.get_full_name() or self.user.username}"


class Attendance(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="attendances")
    session_year = models.ForeignKey(SessionYear, on_delete=models.CASCADE)
    date = models.DateField()

    class Meta:
        unique_together = ("subject", "session_year", "date")

    def __str__(self):
        return f"{self.subject} on {self.date}"


class AttendanceReport(models.Model):
    attendance = models.ForeignKey(Attendance, on_delete=models.CASCADE, related_name="reports")
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="attendance_reports"
    )
    status = models.BooleanField(default=True)  # True = Present, False = Absent

    class Meta:
        unique_together = ("attendance", "student")


class Result(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="results")
    test_marks = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    exam_marks = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        unique_together = ("student", "subject")

    @property
    def total_marks(self):
        return self.test_marks + self.exam_marks


class Feedback(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="feedbacks")
    message = models.TextField()
    reply = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Notification(models.Model):
    recipient = models.ForeignKey(
        User, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications"
    )  # Null = broadcast to all users
    title = models.CharField(max_length=160)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)