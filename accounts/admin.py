from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import Role, UploadModel, UserProfile

# Customize admin site headers
admin.site.site_header = "Frames User Management System"
admin.site.site_title = "Frames Admin"
admin.site.index_title = "User Management Dashboard"

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'description', 'permissions_summary']
    list_filter = ['can_add_users', 'can_edit_users', 'can_delete_users', 'can_manage_roles']
    search_fields = ['name', 'description']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description')
        }),
        ('User Management Permissions', {
            'fields': ('can_view_users', 'can_add_users', 'can_edit_users', 'can_delete_users'),
            'description': 'Permissions for managing users in the system'
        }),
        ('System Permissions', {
            'fields': ('can_manage_roles',),
            'description': 'Administrative permissions for system management'
        }),
    )
    
    def permissions_summary(self, obj):
        """Display a summary of permissions for this role"""
        permissions = []
        if obj.can_view_users:
            permissions.append('<span style="color: green;">View</span>')
        if obj.can_add_users:
            permissions.append('<span style="color: blue;">Add</span>')
        if obj.can_edit_users:
            permissions.append('<span style="color: orange;">Edit</span>')
        if obj.can_delete_users:
            permissions.append('<span style="color: red;">Delete</span>')
        if obj.can_manage_roles:
            permissions.append('<span style="color: purple;">Manage Roles</span>')
        
        if permissions:
            return format_html(' | '.join(permissions))
        return format_html('<span style="color: gray;">No permissions</span>')
    
    permissions_summary.short_description = 'Permissions'

# Use Django's built-in User admin (no custom UserProfile needed)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_active', 'is_staff', 'is_superuser', 'date_joined']
    list_filter = ['is_active', 'is_staff', 'is_superuser', 'date_joined']
    search_fields = ['username', 'first_name', 'last_name', 'email']
    ordering = ['username']

# Unregister the default User admin and register our custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)

@admin.register(UploadModel)
class UploadModelAdmin(admin.ModelAdmin):
    list_display = ['item_code', 'brand', 'name', 'category', 'price', 'attribute_summary', 'uploaded_by', 'upload_date', 'is_active']
    list_filter = ['brand', 'category', 'is_active', 'upload_date', 'uploaded_by']
    search_fields = ['item_code', 'brand', 'name', 'description', 'category']
    readonly_fields = ['upload_date', 'last_modified', 'attribute_count']
    raw_id_fields = ['uploaded_by']
    date_hierarchy = 'upload_date'
    
    fieldsets = (
        ('Mandatory Information', {
            'fields': ('item_code', 'brand'),
            'description': 'Required fields for every upload model'
        }),
        ('Basic Details', {
            'fields': ('name', 'description', 'category', 'price'),
            'description': 'Optional descriptive information'
        }),
        ('Dynamic Attributes', {
            'fields': ('dynamic_attributes', 'attribute_count'),
            'description': 'Flexible attributes stored as JSON'
        }),
        ('Metadata', {
            'fields': ('uploaded_by', 'upload_date', 'last_modified', 'is_active'),
            'classes': ('collapse',)
        }),
    )
    
    def attribute_summary(self, obj):
        """Display a summary of dynamic attributes"""
        if obj.dynamic_attributes:
            attrs = []
            for key, value in obj.dynamic_attributes.items():
                # Truncate long values
                display_value = str(value)[:20] + '...' if len(str(value)) > 20 else str(value)
                attrs.append(f'<span style="background: #e1f5fe; padding: 2px 4px; margin: 1px; border-radius: 3px; font-size: 11px;">{key}: {display_value}</span>')
            
            if len(attrs) > 3:
                # Show first 3 and count of remaining
                display_attrs = attrs[:3]
                remaining = len(attrs) - 3
                display_attrs.append(f'<span style="color: gray; font-size: 11px;">+{remaining} more</span>')
                return mark_safe('<br>'.join(display_attrs))
            else:
                return mark_safe('<br>'.join(attrs))
        return format_html('<span style="color: gray;">No attributes</span>')
    
    attribute_summary.short_description = 'Dynamic Attributes'
    
    def get_readonly_fields(self, request, obj=None):
        """Customize readonly fields based on user permissions and object state"""
        readonly_fields = list(self.readonly_fields)
        
        # If editing existing object, make item_code readonly to prevent conflicts
        if obj:
            readonly_fields.append('item_code')
            
        return readonly_fields
    
    def save_model(self, request, obj, form, change):
        """Set the uploaded_by field to current user when creating"""
        if not change:  # Creating new object
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'profile_image_display', 'created_at', 'updated_at']
    list_filter = ['created_at', 'updated_at']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'user__email']
    raw_id_fields = ['user']
    readonly_fields = ['created_at', 'updated_at']
    
    def profile_image_display(self, obj):
        """Display profile image in admin"""
        if obj.profile_image:
            return format_html('<img src="{}" width="50" height="50" style="border-radius: 50%;" />', obj.profile_image)
        return format_html('<span style="color: gray;">No image</span>')
    
    profile_image_display.short_description = 'Profile Image'