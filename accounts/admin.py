from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CloudDeskUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_active')
    list_filter = ('role', 'is_active')

    # Show the role field in the edit form and in the "add user" form
    fieldsets = UserAdmin.fieldsets + (('CloudDesk', {'fields': ('role',)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('CloudDesk', {'fields': ('role',)}),)
