from rest_framework import serializers
from django.contrib.auth.models import User
from .models import UploadModel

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
