from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db import transaction
from .models import UploadModel
from .serializers import UploadModelSerializer

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def simple_upload_model(request):
    """
    Simple Upload Model API
    Item code and Brand Mandatory, attributes dynamic and optional
    Optional fields: id, category, name, description, price, dynamic_attributes
    """
    try:
        # Extract mandatory fields
        item_code = request.data.get('item_code')
        brand = request.data.get('brand')
        
        # Extract optional fields
        custom_id = request.data.get('id')  # Optional custom ID
        category = request.data.get('category')  # Optional category
        
        # Validation - check mandatory fields
        if not item_code:
            return Response({
                'error': 'Item code is mandatory',
                'required_fields': ['item_code', 'brand'],
                'optional_fields': ['id', 'category', 'name', 'description', 'price', 'dynamic_attributes'],
                'message': 'Please provide item_code to create upload model'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        if not brand:
            return Response({
                'error': 'Brand is mandatory',
                'required_fields': ['item_code', 'brand'],
                'optional_fields': ['id', 'category', 'name', 'description', 'price', 'dynamic_attributes'],
                'message': 'Please provide brand to create upload model'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if item_code already exists
        if UploadModel.objects.filter(item_code=item_code).exists():
            return Response({
                'error': f'Item code "{item_code}" already exists',
                'message': 'Please use a unique item_code'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        # Check if custom ID is provided and already exists
        if custom_id:
            if UploadModel.objects.filter(id=custom_id).exists():
                return Response({
                    'error': f'ID "{custom_id}" already exists',
                    'message': 'Please use a unique ID or let the system auto-generate one'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        # Prepare data for serializer
        upload_data = request.data.copy()
        
        # Set category default if not provided
        if not category:
            upload_data['category'] = 'Eyewear'  # Default category
        
        # Create upload model with serializer
        serializer = UploadModelSerializer(data=upload_data, context={'request': request})
        
        if serializer.is_valid():
            # Save with custom ID if provided
            if custom_id:
                upload_model = serializer.save(id=custom_id)
            else:
                upload_model = serializer.save()
            
            # Simple success response
            return Response({
                'success': True,
                'message': f'Upload model "{item_code}" created successfully',
                'data': {
                    'id': upload_model.id,
                    'item_code': upload_model.item_code,
                    'brand': upload_model.brand,
                    'name': upload_model.name,
                    'description': upload_model.description,
                    'category': upload_model.category,
                    'price': str(upload_model.price) if upload_model.price else None,
                    'dynamic_attributes': upload_model.dynamic_attributes,
                    'attribute_count': upload_model.attribute_count,
                    'uploaded_by': upload_model.uploaded_by.username,
                    'upload_date': upload_model.upload_date.isoformat(),
                    'is_active': upload_model.is_active
                }
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors,
                'required_fields': ['item_code', 'brand'],
                'optional_fields': ['id', 'category', 'name', 'description', 'price', 'dynamic_attributes']
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        return Response({
            'error': 'An unexpected error occurred',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def list_upload_models(request):
    """
    List all upload models
    """
    try:
        upload_models = UploadModel.objects.filter(is_active=True).select_related('uploaded_by')
        serializer = UploadModelSerializer(upload_models, many=True)
        
        return Response({
            'success': True,
            'count': len(serializer.data),
            'data': serializer.data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to retrieve upload models',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
