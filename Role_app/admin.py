from django.contrib import admin
from .models import Role

# Register your models here.

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'description', 'can_view_users', 'can_add_users', 'can_edit_users', 'can_delete_users', 'can_manage_roles']
    list_filter = ['can_view_users', 'can_add_users', 'can_edit_users', 'can_delete_users', 'can_manage_roles']
    search_fields = ['name', 'description']
