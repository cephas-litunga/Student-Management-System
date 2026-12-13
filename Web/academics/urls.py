from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("register/", views.register_course, name="register_course"),
    path("lecturer/courses/", views.lecturer_courses, name="lecturer_courses"),
    path("lecturer/courses/<str:course_code>/", views.course_detail, name="course_detail"),
    path("lecturer/registration/<int:registration_id>/ca/", views.enter_ca, name="enter_ca"),
    path("lecturer/registration/<int:registration_id>/exam/", views.enter_final_exam, name="enter_final_exam"),
    path("results/", views.my_results, name="my_results"),
    path("manage/", views.admin_dashboard, name="admin_dashboard"),
    path("manage/report/", views.course_report, name="course_report"),
    path("my-courses/", views.my_courses, name="my_courses"),
    path("my-courses/<int:registration_id>/drop/", views.drop_course, name="drop_course"),
    path("manage/new-year/", views.new_academic_year, name="new_academic_year"),
    path("profile/", views.profile, name="profile"),
]