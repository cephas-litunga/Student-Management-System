from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from academics.models import StudentProfile, LecturerProfile
from .models import User

class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    extra = 1
    max_num = 1
    can_delete = False

class LecturerProfileInline(admin.StackedInline):
    model = LecturerProfile
    extra = 1
    max_num = 1
    can_delete = False

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Details", {"fields": ("first_name", "last_name", "email", "role")}),
    )
    list_display = ("username", "first_name", "last_name", "role")

    def get_inline_instances(self, request, obj=None):
        if obj is None:  # add page: role isn't known yet, so show both
            inlines = [StudentProfileInline, LecturerProfileInline]
        elif obj.role == "student":
            inlines = [StudentProfileInline]
        elif obj.role == "lecturer":
            inlines = [LecturerProfileInline]
        else:
            inlines = []
        return [i(self.model, self.admin_site) for i in inlines]