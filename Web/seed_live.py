# Demo data for an EMPTY database (the live site). Put this file in Web/.
# Fill in PROGRAM, GENDER and DEPARTMENT below first (see instructions).
# Run from Web/:
#   python manage.py shell -c "exec(open('seed_live.py').read())"
# Safe to re-run: it resets the demo accounts and unpublishes results.

from django.contrib.auth import get_user_model
from academics.models import (
    Course, LecturerProfile, Registration, Result, StudentProfile, SystemSettings,
)

# ---- FILL THESE IN: copy the exact stored values from your local test student ----
PROGRAM = "Computer Science"  
GENDER = "Male"
DEPARTMENT = "Computer Science"
# ----------------------------------------------------------------------------------

if "CHANGE_ME" in (PROGRAM, GENDER, DEPARTMENT):
    raise SystemExit("Edit PROGRAM, GENDER and DEPARTMENT at the top of seed_live.py first.")

User = get_user_model()
PASSWORD = "demo1234"
CURRENT, PREVIOUS = 2026, 2025


def make_user(username, first, last, role):
    user, _ = User.objects.get_or_create(
        username=username,
        defaults=dict(first_name=first, last_name=last, role=role),
    )
    user.first_name, user.last_name, user.role = first, last, role
    user.set_password(PASSWORD)  # reset every run
    user.save()
    return user


# Demo lecturer
lect_user = make_user("lect001", "Mutale", "Kabwe", "lecturer")
lecturer, _ = LecturerProfile.objects.get_or_create(
    user=lect_user,
    defaults=dict(department=DEPARTMENT, phone_number="0970000001"),
)

# Courses
COURSES = {
    "CS250": "Data Structures and Algorithms",
    "MA210": "Engineering Mathematics",
    "CS230": "Computer Architecture",
    "CS240": "Discrete Mathematics",
}
courses = {}
for code, name in COURSES.items():
    course, _ = Course.objects.get_or_create(
        course_code=code,
        defaults=dict(
            course_name=name,
            course_program=PROGRAM,
            year_offered=2,
            lecturer=lecturer,
            has_assignment=False,
        ),
    )
    if course.lecturer is None:
        course.lecturer = lecturer
        course.save()
    courses[code] = course


def enter(reg, target):
    """Enter CA + exam marks that land near `target` (final mark out of 100)."""
    f = target / 100
    result, _ = Result.objects.get_or_create(registration=reg)
    assignment = round(100 * f, 1) if reg.course.has_assignment else None
    result.set_ca(round(20 * f, 1), 20, round(20 * f, 1), 20, assignment)
    result.set_final_exam(round(100 * f, 1))


# (username, first, last, study_mode, 2025 history {course: mark}, 2026 {course: (attempt, mark)})
STUDENTS = [
    # all pass -> cleared
    ("260101", "Mulenga", "Banda", "full_time", {},
     {"CS250": (1, 80), "MA210": (1, 70), "CS230": (1, 90), "CS240": (1, 64)}),
    # 2 fails (MA210 D, CS230 D+) -> carried
    ("260102", "Chanda", "Phiri", "full_time", {},
     {"CS250": (1, 52), "MA210": (1, 30), "CS230": (1, 45), "CS240": (1, 76)}),
    # 3 fails (CS250, MA210, CS240) -> becomes part-time
    ("260103", "Mwiza", "Zulu", "full_time", {},
     {"CS250": (1, 30), "MA210": (1, 45), "CS230": (1, 58), "CS240": (1, 35)}),
    # part-time, failed in 2025, passes both repeats -> back to full-time
    ("260104", "Bwalya", "Mumba", "part_time", {"CS250": 30, "MA210": 35},
     {"CS250": (2, 58), "MA210": (2, 64)}),
    # part-time, passes one repeat, fails the other -> still part-time
    ("260105", "Tendai", "Lungu", "part_time", {"CS230": 30, "CS240": 35},
     {"CS230": (2, 52), "CS240": (2, 30)}),
]

for username, first, last, mode, history, marks in STUDENTS:
    user = make_user(username, first, last, "student")
    profile, _ = StudentProfile.objects.get_or_create(
        user=user,
        defaults=dict(
            program=PROGRAM,
            year_of_study=2,
            age=20,
            phone_number="0970000000",
            gender=GENDER,
        ),
    )
    # reset, so the script can be run again
    profile.year_of_study = 2
    profile.study_mode = mode
    profile.progression_processed = False
    profile.save()

    for code, mark in history.items():
        reg, _ = Registration.objects.get_or_create(
            student=profile, course=courses[code], attempts=1,
            defaults=dict(academic_year=PREVIOUS),
        )
        enter(reg, mark)

    for code, (attempt, mark) in marks.items():
        reg, _ = Registration.objects.get_or_create(
            student=profile, course=courses[code], attempts=attempt,
            defaults=dict(academic_year=CURRENT),
        )
        enter(reg, mark)

settings_obj = SystemSettings.load()
settings_obj.current_academic_year = CURRENT
settings_obj.results_published = False
settings_obj.save()

print("Done. Demo logins: lect001 and", [s[0] for s in STUDENTS], "password:", PASSWORD)
