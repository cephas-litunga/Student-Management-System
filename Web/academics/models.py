from django.conf import settings
from django.db import models

# Create your models here.
class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    program = models.CharField(max_length=100)
    year_of_study = models.PositiveSmallIntegerField(default=1)
    age = models.PositiveSmallIntegerField()
    phone_number = models.CharField(max_length=15)
    gender = models.CharField(max_length=1, choices=[("M", "Male"), ("F", "Female")])

    STUDY_MODE_CHOICES = [
        ("full_time", "Full-time"), 
        ("part_time", "Part-time"),
    ]
    study_mode = models.CharField(max_length=10, choices=STUDY_MODE_CHOICES, default="full-time")
    progression_processed = models.BooleanField(default=False)  
    
    def __str__(self):
        return f"{self.user.username} - {self.user.get_full_name()}"

    MAX_COURSES = 8
    FAILED_GRADES = ("D+", "D")

    def can_register(self, course):
        """Return (True, "") or (False, reason)."""
        if self.program != course.course_program:
            return False, f"This course is for {course.course_program} students."

        unfinished = self.registrations.filter(
            models.Q(result__isnull=True)
            | models.Q(result__final_grade__isnull=True)
            | models.Q(result__final_grade="")
        )
        if unfinished.filter(course=course).exists():
            return False, "You already have an active registration for this course."

        if unfinished.count() >= self.MAX_COURSES:
            return False, f"You have reached the maximum of {self.MAX_COURSES} active courses."

        latest = self.registrations.filter(course=course).order_by("-attempts").first()

        if latest:
            # Completed attempt exists: only a fail can be repeated
            grade = getattr(getattr(latest, "result", None), "final_grade", "")
            if grade not in self.FAILED_GRADES:
                return False, "You have already passed this course."
        else:
            # Never taken before
            if self.study_mode == "part_time":
                return False, "Part-time students can only re-register for failed courses."
            if course.year_offered < self.year_of_study:
                return False, "Lower-year courses are only open if you failed them."
            if course.year_offered > self.year_of_study:
                return False, (
                    f"This is a Year {course.year_offered} course. "
                    f"You are in Year {self.year_of_study}."
                )

        return True, ""

    def results_status(self):
        """Return "none", "processing", "unpublished" or "ready"."""
        total = self .registrations.count()
        with_result = self.registrations.filter(result__isnull=False).count()
        complete = self.registrations.filter(result__isnull=False).exclude(result__final_grade="").count()

        if total == 0 or with_result == 0:
            return "none"
        if complete < total:
            return "processing"
        if not SystemSettings.load().results_published:
            return "unpublished"
        return "ready"

    def current_registrations(self, year=None):
        """Latest attempt per course, current academic year only."""
        if year is None:
            year = SystemSettings.load().current_academic_year
        regs = (
            self.registrations.filter(academic_year=year)
            .select_related("course")
            .order_by("course_id", "-attempts")
        )
        latest = {}
        for reg in regs:
            latest.setdefault(reg.course_id, reg)  # first = highest attempt
        return list(latest.values())

    def results_status(self):
        """none / processing / unpublished / ready"""
        regs = self.current_registrations()
        if not regs:
            return "none"

        for reg in regs:
            result = getattr(reg, "result", None)
            if result is None or not result.final_grade:
                return "processing"

        if not SystemSettings.load().results_published:
            return "unpublished"
        return "ready"


    def progression(self):
        """Return (outcome, failed_courses) once all current grades exist, else None."""
        if self.results_status() in ("none", "processing"):
            return None
            
        failed = [
            reg.course
            for reg in self.current_registrations()
            if reg.result.final_grade in self.FAILED_GRADES
        ]

        if self.study_mode == "part_time":
            outcome = "returning" if not failed else "still_part_time"
            return outcome, failed
        
        if len(failed) == 0:
            outcome = "cleared"
        elif len(failed) <= 2:
            outcome = "carried"
        else:
            outcome = "part_time"

        return outcome, failed

    def promote(self):
        """Apply academic progression rules once per academic year."""
        if self.progression_processed:
            return

        p = self.progression()
        if p is None:
            return

        outcome, failed = p

        if outcome in ("cleared", "carried", "returning"):
            self.year_of_study += 1
            if outcome == "returning":
                self.study_mode = "full_time"
        elif outcome == "part_time":
            self.study_mode = "part_time"
        elif outcome == "still_part_time":
            pass

        self.progression_processed = True
        self.save()


class LecturerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    department = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)

    def __str__(self):
        return self.user.get_full_name()

class Course(models.Model):
    course_code = models.CharField(max_length=10, primary_key=True)
    course_name = models.CharField(max_length=100)
    course_program = models.CharField(max_length=50)
    year_offered = models.PositiveSmallIntegerField()
    lecturer = models.ForeignKey(
        LecturerProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="courses",
    )
    has_assignment = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.course_code} - {self.course_name}"

class Registration(models.Model):
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="registrations"
    )
    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name="registrations"
    )
    registration_date = models.DateTimeField(auto_now_add=True)

    attempts = models.PositiveSmallIntegerField(default=1)

    academic_year = models.PositiveSmallIntegerField(default=2026)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course", "attempts"],
                name="unique_registration_attempt",
            )
        ]

    def __str__(self):
        return f"{self.student.user.username} - {self.course.course_code} (attempt {self.attempts})"

class Result(models.Model):
    registration = models.OneToOneField(Registration, on_delete=models.CASCADE, related_name="result")
    test1 = models.FloatField(default=0)
    test2 = models.FloatField(default=0)
    assignment = models.FloatField(default=0)
    continuous_assessment = models.FloatField(default=0)
    final_exam = models.FloatField(default=0, null=True, blank=True)
    final_mark = models.FloatField(default=0, null=True, blank=True)
    final_grade = models.CharField(max_length=2, null=True, blank=True)

    def __str__(self):
        return f"{self.registration} - {self.final_grade or 'CA only'}"

    def set_final_exam(self, exam_score):
        self.final_exam = (exam_score / 100) * 60
        self.final_mark = self.continuous_assessment + self.final_exam
        self.final_grade = self.assign_grade()
        self.save()

    def assign_grade(self):
        if self.final_mark is None:
            return ""

        grade_ranges = [
            (86, "A+"),
            (76, "A"),
            (68, "B+"),
            (62, "B"),
            (56, "C+"),
            (50, "C"),
            (40, "D+"),
        ]
        for minimum, grade in grade_ranges:
            if self.final_mark >= minimum:
                return grade
        return "D"

    def set_ca(self, test1_score, test1_total, test2_score, test2_total,
           assignment_score=None):
        has_assignment = self.registration.course.has_assignment
        test_weight = 15 if has_assignment else 20

        self.test1 = (test1_score / test1_total) * test_weight
        self.test2 = (test2_score / test2_total) * test_weight

        if has_assignment:
            self.assignment = (assignment_score / 100) * 10
        else:
            self.assignment = 0

        self.continuous_assessment = self.test1 + self.test2 + self.assignment

        if self.final_exam is not None:
            self.final_mark = self.continuous_assessment + self.final_exam
            self.final_grade = self.assign_grade()
        self.save()

class SystemSettings(models.Model):
    results_published = models.BooleanField(default=False)
    current_academic_year = models.PositiveSmallIntegerField(default=2026)
    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "System Settings"

    class Meta:
        verbose_name_plural = "System Settings"
