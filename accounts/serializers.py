from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Role, UploadModel

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name', 'description']

class UserSerializer(serializers.ModelSerializer):
    """Serializer for Django User model - replaces UserProfile"""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 
                 'is_staff', 'is_superuser', 'is_active', 'date_joined', 'full_name']
        read_only_fields = ['id', 'date_joined']
    
    def get_full_name(self, obj):
        """Get user's full name"""
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username

class UploadModelSerializer(serializers.ModelSerializer):
    uploaded_by = serializers.CharField(source='uploaded_by.username', read_only=True)
    
    class Meta:
        model = UploadModel
        fields = ['id', 'item_code', 'brand', 'name', 'description', 'category', 
                 'price', 'dynamic_attributes', 'image', 'excel_file', 'uploaded_by', 'upload_date']
        
    def validate(self, data):
        if not data.get('item_code'):
            raise serializers.ValidationError("Item code is mandatory")
        if not data.get('brand'):
            raise serializers.ValidationError("Brand is mandatory")
        return data

class CustomLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
