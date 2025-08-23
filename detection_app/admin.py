from django.contrib import admin
from .models import FrameDetection

@admin.register(FrameDetection)
class FrameDetectionAdmin(admin.ModelAdmin):
    list_display = ['shelf_id', 'clinic_name', 'shelf_name', 'updated_date', 'created_by', 'is_active']
    list_filter = ['is_active', 'updated_date', 'created_at', 'clinic_name']
    search_fields = ['shelf_id', 'clinic_name', 'shelf_name', 'created_by__username']
    readonly_fields = ['shelf_id', 'created_at', 'updated_date']
    ordering = ['-updated_date']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('shelf_id', 'clinic_name', 'shelf_name', 'is_active')
        }),
        ('Detection Data', {
            'fields': ('detection_results',),
            'classes': ('collapse',)
        }),
        ('Result Images', {
            'fields': ('result_image_filename', 'result_image_path', 'result_image_url'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_date'),
            'classes': ('collapse',)
        }),
    )
