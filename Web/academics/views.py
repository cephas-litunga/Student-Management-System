from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import request
from django.shortcuts import get_object_or_404, redirect
from django.shortcuts import redirect, render
from .models import Course, Registration, Result, StudentProfile, LecturerProfile, SystemSettings
from .forms import CAForm, FinalExamForm
from django.db.models import Count, Q
from django.db import transaction, IntegrityError
from .forms import StudentContactForm, LecturerContactForm

@login_required
def dashboard(request):
    return render(request, "dashboard.html", {"role": request.user.role})

@login_required
def register_course(request):
    student = request.user.studentprofile  # adjust if your related_name differs

    if request.method == "POST":
        course = get_object_or_404(Course, course_code=request.POST.get("course_code"))

        # Always re-check on the server, never trust the form
        ok, reason = student.can_register(course)
        if not ok:
            messages.error(request, reason)
            return redirect("register_course")

        latest = (
            student.registrations.filter(course=course)
            .order_by("-attempts")
            .first()
        )
        attempts = latest.attempts + 1 if latest else 1

        year = SystemSettings.load().current_academic_year
        try:
            with transaction.atomic():
                Registration.objects.create(
                    student=student, course=course, attempts=attempts, academic_year=year
                )
        except IntegrityError:
            messages.error(request, "You are already registered for this course.")
        else:
            label = f"{course.course_code} (repeat)" if attempts > 1 else course.course_code
            messages.success(request, f"Registered for {label}.")
        return redirect("register_course")

    # GET: only show courses this student can actually take
    candidates = Course.objects.filter(course_program=student.program)
    available = [c for c in candidates if student.can_register(c)[0]]

    return render(request, "register.html", {
        "courses": available,
        "student": student,
    })

@login_required
def lecturer_courses(request):
    if request.user.role != "lecturer":
        return redirect("dashboard")
    lecturer = request.user.lecturerprofile
    return render(request, "lecturer_courses.html", {"courses": lecturer.courses.all()})

@login_required
def course_detail(request, course_code):
    if request.user.role != "lecturer":
        return redirect("dashboard")
    course = get_object_or_404(Course, pk=course_code, lecturer=request.user.lecturerprofile)
    if request.method == "POST":
        course.has_assignment = not course.has_assignment
        course.save()
        return redirect("course_detail", course_code=course_code)
    year = SystemSettings.load().current_academic_year
    registrations = course.registrations.filter(academic_year=year).select_related("student__user", "result")
    return render(request, "course_detail.html", {"course": course, "registrations": registrations})

def _lecturer_registration(request, registration_id):
    # only registrations in courses assigned to this lecturer
    return get_object_or_404(
        Registration.objects.select_related("student__user", "course"),
        pk=registration_id,
        course__lecturer=request.user.lecturerprofile,
    )

@login_required
def enter_ca(request, registration_id):
    if request.user.role != "lecturer":
        return redirect("dashboard")
    registration = _lecturer_registration(request, registration_id)
    form = CAForm(request.POST or None,
                  has_assignment=registration.course.has_assignment)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        result, _ = Result.objects.get_or_create(registration=registration)
        result.set_ca(d["test1_score"], d["test1_total"],
                      d["test2_score"], d["test2_total"],
                      d.get("assignment_score"))
        messages.success(request, "CA marks saved.")
        return redirect("course_detail", course_code=registration.course.course_code)
    return render(request, "mark_form.html",
                  {"title": "Enter CA Marks", "registration": registration, "form": form})

@login_required
def enter_final_exam(request, registration_id):
    if request.user.role != "lecturer":
        return redirect("dashboard")
    registration = _lecturer_registration(request, registration_id)
    result = Result.objects.filter(registration=registration).first()
    if result is None:
        messages.error(request, "Enter CA marks first.")
        return redirect("course_detail", course_code=registration.course.course_code)
    form = FinalExamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        result.set_final_exam(form.cleaned_data["exam_score"])
        messages.success(request, "Final exam saved.")
        return redirect("course_detail", course_code=registration.course.course_code)
    return render(request, "mark_form.html",
                  {"title": "Enter Final Exam", "registration": registration,
                   "form": form, "result": result})

@login_required
def my_results(request):
    if request.user.role != "student":
        return redirect("dashboard")
    student = request.user.studentprofile
    current = SystemSettings.load().current_academic_year

    try:
        year = int(request.GET.get("year", current))
    except ValueError:
        year = current
    tab = request.GET.get("tab", "ca")
    years = sorted(
        set(student.registrations.values_list("academic_year", flat=True)),
        reverse=True,
    )

    regs = student.current_registrations(year)
    ca_rows = [r.result for r in regs if hasattr(r, "result")]

    if year == current:
        status = student.results_status()
        final_rows = ca_rows if status == "ready" else None
        progression = student.progression() if status == "ready" else None
    else:
        status = "ready"
        final_rows = [r for r in ca_rows if r.final_grade]
        progression = None

    return render(request, "my_results.html", {
        "tab": tab, "year": year, "years": years, "status": status,
        "ca_rows": ca_rows, "final_rows": final_rows, "progression": progression,
    })

@login_required
def admin_dashboard(request):
    if request.user.role != "admin":
        return redirect("dashboard")
    settings_obj = SystemSettings.load()

    if request.method == "POST":
        settings_obj.results_published = not settings_obj.results_published
        settings_obj.save()

        if settings_obj.results_published:
            processed_count = 0
            with transaction.atomic():
                for student in StudentProfile.objects.all():
                    was_processed = student.progression_processed
                    student.promote()
                    if not was_processed and student.progression_processed:
                        processed_count += 1
                messages.success(
                    request,
                    f"Results are now published. {processed_count} students processed.",
                )
        else:
            messages.success(request, "Results are now unpublished.")

        return redirect("admin_dashboard")

    return render(request, "admin_dashboard.html", {
        "published": settings_obj.results_published,
        "students": StudentProfile.objects.count(),
        "lecturers": LecturerProfile.objects.count(),
        "courses": Course.objects.count(),
        "results": Result.objects.count(),
    })


@login_required
def course_report(request):
    if request.user.role != "admin":
        return redirect("dashboard")

    year = SystemSettings.load().current_academic_year
    done = Q(registrations__academic_year=year, registrations__result__final_exam__isnull=False)

    courses = Course.objects.annotate(
        completed=Count("registrations__result", filter=done),
        passed=Count(
            "registrations__result",
            filter=done & ~Q(registrations__result__final_grade__in=StudentProfile.FAILED_GRADES),
        ),
    )

    rows = []
    for course in courses:
        failed = course.completed - course.passed
        pass_rate = "N/A" if course.completed == 0 else f"{(course.passed / course.completed) * 100:.1f}%"
        rows.append({
            "course": course,
            "completed": course.completed,
            "passed": course.passed,
            "failed": failed,
            "pass_rate": pass_rate
        })
    return render(request, "course_report.html", {"rows": rows})

@login_required
def my_courses(request):
    if request.user.role != "student":
        return redirect("dashboard")
    student = request.user.studentprofile
    registrations = student.current_registrations()
    return render(request, "my_courses.html", {"registrations": registrations})

@login_required
def drop_course(request, registration_id):
    if request.user.role != "student":
        return redirect("dashboard")
    registration = get_object_or_404(Registration, pk=registration_id, student=request.user.studentprofile)

    if hasattr(registration, "result"):
        messages.error(request, "Cannot drop a course with results entered.")
        return redirect("my_courses")
    if request.method == "POST":
        registration.delete()
        messages.success(request, f"Dropped {registration.course.course_code}.")
        return redirect("my_courses")
    return render(request, "drop_course.html", {"registration": registration})

@login_required
def new_academic_year(request):
    if request.user.role != "admin":
        return redirect("dashboard")
    settings_obj = SystemSettings.load()
    if request.method == "POST":
        with transaction.atomic():
            settings_obj.current_academic_year += 1
            settings_obj.results_published = False
            settings_obj.save()
            StudentProfile.objects.update(progression_processed=False)
        messages.success(
            request,
            f"Advanced to academic year {settings_obj.current_academic_year}.",
        )
        return redirect("admin_dashboard")
    return render(request, "new_academic_year.html", {
        "current_year": settings_obj.current_academic_year,
        "published": settings_obj.results_published,
    })

@login_required
def profile(request):
    if request.user.role == "student":
        obj, form_class = request.user.studentprofile, StudentContactForm
    elif request.user.role == "lecturer":
        obj, form_class = request.user.lecturerprofile, LecturerContactForm
    else:
        return redirect("dashboard")

    form = form_class(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")

    return render(request, "profile.html", {"profile": obj, "form": form})