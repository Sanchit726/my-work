from django.db import models

# Create your models here.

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
