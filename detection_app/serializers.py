from rest_framework import serializers
from django.contrib.auth.models import User
from .models import FrameDetection

class FrameDetectionSerializer(serializers.ModelSerializer):
    created_by = serializers.CharField(source='created_by.username', read_only=True)
    
    class Meta:
        model = FrameDetection
        fields = ['id', 'shelf_id', 'clinic_name', 'shelf_name', 'updated_date', 
                 'detection_results', 'result_image_filename', 'result_image_path', 
                 'result_image_url', 'created_by', 'created_at', 'is_active']
        read_only_fields = ['id', 'shelf_id', 'updated_date', 'created_at']
        
    def validate(self, data):
        if not data.get('clinic_name'):
            raise serializers.ValidationError("Clinic name is required")
        if not data.get('shelf_name'):
            raise serializers.ValidationError("Shelf name is required")
        return data
