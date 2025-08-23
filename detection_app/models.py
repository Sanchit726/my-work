from django.db import models
from django.contrib.auth.models import User
import uuid

# Frame Detection Models for detection_app

class FrameDetection(models.Model):
    """Model to store frame detection results"""
    shelf_id = models.CharField(max_length=255, unique=True, default=uuid.uuid4)
    clinic_name = models.CharField(max_length=200)
    shelf_name = models.CharField(max_length=200)
    updated_date = models.DateTimeField(auto_now=True)
    detection_results = models.JSONField(default=dict)  # Store JSON detection data
    result_image_filename = models.CharField(max_length=255, blank=True, null=True)
    result_image_path = models.CharField(max_length=500, blank=True, null=True)
    result_image_url = models.CharField(max_length=500, blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='detection_created')
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-updated_date']
        
    def __str__(self):
        return f"{self.clinic_name} - {self.shelf_name} ({self.shelf_id})"
