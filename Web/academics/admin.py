from django.contrib import admin
from .models import StudentProfile, LecturerProfile, Course, Registration, Result, SystemSettings


# Register your models here.
admin.site.register(StudentProfile)
admin.site.register(LecturerProfile)
admin.site.register(Course)
admin.site.register(Registration)
admin.site.register(Result)
admin.site.register(SystemSettings)