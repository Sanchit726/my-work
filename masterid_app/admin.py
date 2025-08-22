from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from .models import UploadModel

# Customize admin site headers
admin.site.site_header = "Frames Master ID Management System"
admin.site.site_title = "Frames Admin"
admin.site.index_title = "Master ID Dashboard"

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
        ('Files', {
            'fields': ('image', 'excel_file'),
            'description': 'Optional file uploads'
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
