from django.db import models
from django.contrib.auth.models import User

# Create your models here.

class UserProfile(models.Model):
    """User profile model to store additional user information"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    profile_image = models.CharField(max_length=255, blank=True, null=True)  # Store image path
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s profile"

class Role(models.Model):
    """Define different user roles with specific permissions"""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    
    # Permissions
    can_view_users = models.BooleanField(default=False)
    can_add_users = models.BooleanField(default=False)
    can_edit_users = models.BooleanField(default=False)
    can_delete_users = models.BooleanField(default=False)
    can_manage_roles = models.BooleanField(default=False)
    
    def __str__(self):
        return self.name

class UploadModel(models.Model):
    """Upload model with mandatory item_code and brand"""
    item_code = models.CharField(max_length=100, unique=True)  # Mandatory
    brand = models.CharField(max_length=100)  # Mandatory
    name = models.CharField(max_length=200, blank=True, default='')
    description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=100, blank=True, default='Eyewear')
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    dynamic_attributes = models.JSONField(default=dict, blank=True)  # Dynamic attributes
    
    # File upload fields (optional)
    image = models.ImageField(upload_to='uploads/images/', null=True, blank=True)
    excel_file = models.FileField(upload_to='uploads/excel/', null=True, blank=True)
    
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    upload_date = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    @property
    def attribute_count(self):
        """Count of dynamic attributes"""
        return len(self.dynamic_attributes) if self.dynamic_attributes else 0
    
    def __str__(self):
        return f"{self.item_code} - {self.brand}"
