# Student Information System (Web)

A Django version of my Student Information System. It started as a C++ console app (see `../Console`), moved to SQLite, and is now a web app with separate logins for students, lecturers and an admin.

**Live demo:** https://cephassms.pythonanywhere.com

## Try it

| Role | Username | Password |
|---|---|---|
| Student (cleared the year) | `260101` | `demo1234` |
| Student (carries 2 courses) | `260102` | `demo1234` |
| Student (goes part-time) | `260103` | `demo1234` |
| Lecturer | `lect001` | `demo1234` |

The data is made up. Anyone can log in, so the demo gets reset now and then.

## Screenshots

| Login | Student results (CA) |
|---|---|
| ![Login](docs/screenshots/login.png) | ![CA results](docs/screenshots/student-results-ca.png) |

| Final results and progression | Lecturer class list |
|---|---|
| ![Final results](docs/screenshots/student-final-carried.png) | ![Class list](docs/screenshots/lecturer-class-list.png) |

| Admin dashboard | Course report |
|---|---|
| ![Admin dashboard](docs/screenshots/admin-dashboard.png) | ![Course report](docs/screenshots/course-report.png) |

## What it does

**Students**
- Register for courses (and drop one before marks are entered)
- See CA marks as soon as a lecturer enters them
- See final grades only once every registered course is graded and the admin has published
- See a progression note under their final grades
- View results from previous academic years
- Edit their phone number and change their password

**Lecturers**
- See the courses assigned to them and their class lists
- Toggle whether a course has an assignment
- Enter CA marks and final exam scores

**Admin**
- Publish or unpublish results (publishing also applies promotion)
- View a course performance report (completed, passed, failed, pass rate)
- Start a new academic year
- Create users, courses and assignments in the Django admin

Accounts are created by the admin (there is no self sign-up). The username is the student or lecturer ID.

## Rules

**Marks**
- CA is out of 40. Without an assignment: two tests, each worth 20. With an assignment: two tests worth 15 each, plus an assignment worth 10.
- The final exam is worth 60. Final mark = CA + exam.
- Grades: 86+ A+, 76 A, 68 B+, 62 B, 56 C+, 50 C, 40 D+, below 40 D. D+ and D are fails.

**Registration**
- Only courses from your programme.
- No courses above your year.
- A lower-year course only if you failed it before (a repeat).
- Part-time students can only register for failed courses.
- Maximum of 8 active courses.

**Progression** (applied automatically when results are published)
- No fails: cleared, move up a year.
- 1 or 2 fails: carry those courses, stay full-time, move up and repeat them.
- 3 or more fails: become part-time, stay in the same year, repeat only the failed courses.
- A part-time student who clears all repeats returns to full-time and moves up a year.
- Each repeat is a new attempt, so the old attempt and its result stay on record.
- Each student has a processed flag, so publishing twice never promotes anyone twice.

## Tech

- Django 6.1, SQLite
- Pico CSS (via CDN)
- Two apps: `accounts` (custom user with a role) and `academics` (profiles, courses, registrations, results, system settings)
- Hosted on PythonAnywhere. Secrets and the debug flag come from environment variables.

## Run it locally

Python 3.12 to 3.14.

```
git clone https://github.com/cephas-litunga/Student-Management-System.git
cd Student-Management-System/Web
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

Create a `.env` file next to `manage.py`:

```
DJANGO_SECRET_KEY=any-long-random-string
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Then:

```
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `/admin/`, log in, and set the superuser's **role** to `admin`. After that you can create courses, lecturers and students.

## Planned

- Bulk marks entry for lecturers
- Course statistics and CSV export of class lists
- Tests for the registration and progression rules
- Handling for final-year students
