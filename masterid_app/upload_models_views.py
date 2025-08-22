from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.db import models
from .models import UploadModel
from .serializers import UploadModelSerializer
import json

# Helper function for standardized API responses
def create_response(error=False, message="", status_code=200, message_code="OK", data=None, error_message=None):
    """
    Create standardized API response format
    """
    response_data = {
        "error": error,
        "message": message,
        "statusCode": status_code,
        "messageCode": message_code,
        "data": data if data is not None else ({} if not error else [])
    }
    
    # Add errorMessage field only for error responses
    if error and error_message:
        response_data["errorMessage"] = error_message
    
    return Response(response_data, status=status_code)

# CREATE UPLOAD MODEL FROM STATIC DATA API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_upload_model_view(request):
    """
    Create upload model from static test data
    Required: item_code, brand
    Optional: name, description, category, price, image, excel_file
    """
    try:
        import json
        import os
        
        # Get data from either form data or JSON body
        # Handle case-insensitive field names
        if hasattr(request, 'data') and request.data:
            # DRF parsed data (works for both JSON and form data)
            item_code = (request.data.get('item_code') or 
                        request.data.get('Item_code') or 
                        request.data.get('ITEM_CODE') or
                        request.data.get('itemCode'))
            brand = (request.data.get('brand') or 
                    request.data.get('Brand') or 
                    request.data.get('BRAND'))
            
            # Optional fields
            name = (request.data.get('name') or 
                   request.data.get('Name') or 
                   request.data.get('NAME') or '')
            description = (request.data.get('description') or 
                         request.data.get('Description') or 
                         request.data.get('DESCRIPTION') or '')
            category = (request.data.get('category') or 
                       request.data.get('Category') or 
                       request.data.get('CATEGORY') or 'Eyewear')
            price = (request.data.get('price') or 
                    request.data.get('Price') or 
                    request.data.get('PRICE'))
            
            # Files
            image = request.FILES.get('image')
            excel_file = request.FILES.get('excel_file')
            
            # Dynamic attributes (as JSON string or dict)
            dynamic_attributes = request.data.get('dynamic_attributes', {})
            if isinstance(dynamic_attributes, str):
                try:
                    dynamic_attributes = json.loads(dynamic_attributes)
                except json.JSONDecodeError:
                    dynamic_attributes = {}
        
        else:
            return create_response(error=True, message="No data provided", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Request data is required")
        
        # Validate mandatory fields
        if not item_code:
            return create_response(error=True, message="item_code is required", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="item_code field is mandatory")
        
        if not brand:
            return create_response(error=True, message="brand is required", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="brand field is mandatory")
        
        # Check if item_code already exists
        if UploadModel.objects.filter(item_code=item_code).exists():
            return create_response(error=True, message=f"Item code '{item_code}' already exists", 
                                 status_code=400, message_code="BAD_REQUEST", 
                                 error_message="Duplicate item code not allowed")
        
        # Convert price to proper format
        try:
            if price and price != '':
                price = float(price)
            else:
                price = None
        except (ValueError, TypeError):
            price = None
        
        # Create the upload model
        upload_model = UploadModel.objects.create(
            item_code=item_code,
            brand=brand,
            name=name,
            description=description,
            category=category,
            price=price,
            dynamic_attributes=dynamic_attributes,
            image=image,
            excel_file=excel_file,
            uploaded_by=request.user
        )
        
        # Serialize the created model
        serializer = UploadModelSerializer(upload_model)
        
        return create_response(error=False, message=f"Upload model '{item_code}' created successfully", 
                             status_code=201, message_code="CREATED", data=serializer.data)
        
    except Exception as e:
        return create_response(error=True, message="Failed to create upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# EDIT UPLOAD MODEL API
@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def edit_upload_model_view(request):
    """
    Edit upload model
    Required: id or item_code
    Optional: brand, name, description, category, price, dynamic_attributes
    """
    try:
        # Get model identifier
        model_id = request.data.get('id')
        item_code = request.data.get('item_code')
        
        if not model_id and not item_code:
            return create_response(error=True, message="Either 'id' or 'item_code' is required", 
                                 status_code=400, message_code="BAD_REQUEST", 
                                 error_message="Model identifier is required")
        
        # Find the upload model
        try:
            if model_id:
                upload_model = UploadModel.objects.get(id=model_id)
            else:
                upload_model = UploadModel.objects.get(item_code=item_code)
        except UploadModel.DoesNotExist:
            return create_response(error=True, message="Upload model not found", status_code=404, 
                                 message_code="NOT_FOUND", error_message="Model does not exist")
        
        # Update fields if provided
        if 'brand' in request.data:
            upload_model.brand = request.data['brand']
        if 'name' in request.data:
            upload_model.name = request.data['name']
        if 'description' in request.data:
            upload_model.description = request.data['description']
        if 'category' in request.data:
            upload_model.category = request.data['category']
        if 'price' in request.data:
            try:
                upload_model.price = float(request.data['price']) if request.data['price'] else None
            except (ValueError, TypeError):
                pass  # Keep current price if invalid
        
        # Handle dynamic attributes
        if 'dynamic_attributes' in request.data:
            dynamic_attrs = request.data['dynamic_attributes']
            if isinstance(dynamic_attrs, str):
                try:
                    dynamic_attrs = json.loads(dynamic_attrs)
                except json.JSONDecodeError:
                    dynamic_attrs = {}
            upload_model.dynamic_attributes = dynamic_attrs
        
        # Handle file uploads
        if 'image' in request.FILES:
            upload_model.image = request.FILES['image']
        if 'excel_file' in request.FILES:
            upload_model.excel_file = request.FILES['excel_file']
        
        upload_model.save()
        
        # Serialize updated model
        serializer = UploadModelSerializer(upload_model)
        
        return create_response(error=False, message=f"Upload model '{upload_model.item_code}' updated successfully", 
                             status_code=200, message_code="OK", data=serializer.data)
        
    except Exception as e:
        return create_response(error=True, message="Failed to update upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# DELETE UPLOAD MODEL API
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_upload_model_view(request, model_id):
    """
    Delete upload model by ID
    """
    try:
        upload_model = UploadModel.objects.get(id=model_id)
        item_code = upload_model.item_code
        upload_model.delete()
        
        return create_response(error=False, message=f"Upload model '{item_code}' deleted successfully", 
                             status_code=200, message_code="OK", 
                             data={"deleted_id": model_id, "deleted_item_code": item_code})
        
    except UploadModel.DoesNotExist:
        return create_response(error=True, message="Upload model not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="Model does not exist")
    except Exception as e:
        return create_response(error=True, message="Failed to delete upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# LIST UPLOAD MODELS API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_upload_models_view(request):
    """
    List upload models with pagination and filtering
    Query parameters:
    - page: Page number (default: 1)
    - limit: Items per page (default: 10)
    - search: Search in item_code, brand, name (optional)
    - category: Filter by category (optional)
    - uploaded_by: Filter by user ID (optional)
    """
    try:
        # Get query parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '')
        category = request.GET.get('category', '')
        uploaded_by = request.GET.get('uploaded_by', '')
        
        # Base query
        models = UploadModel.objects.filter(is_active=True)
        
        # Apply search filter
        if search:
            from django.db.models import Q
            models = models.filter(
                Q(item_code__icontains=search) |
                Q(brand__icontains=search) |
                Q(name__icontains=search)
            )
        
        # Apply category filter
        if category:
            models = models.filter(category__iexact=category)
        
        # Apply uploaded_by filter
        if uploaded_by:
            models = models.filter(uploaded_by__id=uploaded_by)
        
        # Count total
        total_count = models.count()
        
        # Apply pagination
        start = (page - 1) * limit
        end = start + limit
        models = models.order_by('-upload_date')[start:end]
        
        # Serialize data
        serializer = UploadModelSerializer(models, many=True)
        
        return create_response(
            error=False, message="Upload models fetched successfully", status_code=200, message_code="OK",
            data={
                'models': {'count': len(serializer.data), 'data': serializer.data},
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total_count,
                    'pages': (total_count + limit - 1) // limit
                },
                'filters_applied': {
                    'search': search,
                    'category': category,
                    'uploaded_by': uploaded_by
                }
            }
        )
        
    except Exception as e:
        return create_response(error=True, message="Failed to fetch upload models", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# AUTOCOMPLETE API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def autocomplete_view(request, search_term):
    """
    Autocomplete suggestions for upload models
    Returns matching item_codes, brands, and names
    """
    try:
        # Load static test data
        import os
        from django.conf import settings
        
        static_file_path = os.path.join(settings.BASE_DIR, 'accounts', 'static_test_data.json')
        
        suggestions = []
        
        # Check if static file exists
        if os.path.exists(static_file_path):
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames = static_data.get('frames', [])
                
                # Search in static data
                for frame in frames:
                    if (search_term.lower() in frame.get('item_code', '').lower() or
                        search_term.lower() in frame.get('brand', '').lower() or
                        search_term.lower() in frame.get('name', '').lower()):
                        suggestions.append({
                            "id": frame['id'],
                            "item_code": frame['item_code'],
                            "brand": frame['brand'],
                            "name": frame['name'],
                            "description": frame['description'],
                            "category": frame['category'],
                            "price": frame['price']
                        })
        
        # Also search in database
        from django.db.models import Q
        db_models = UploadModel.objects.filter(
            Q(item_code__icontains=search_term) |
            Q(brand__icontains=search_term) |
            Q(name__icontains=search_term)
        )[:5]  # Limit database results
        
        for model in db_models:
            suggestions.append({
                "id": model.id,
                "item_code": model.item_code,
                "brand": model.brand,
                "name": model.name,
                "description": model.description,
                "category": model.category,
                "price": str(model.price) if model.price else None
            })
        
        # Limit to 10 results
        suggestions = suggestions[:10]
        
        return create_response(error=False, message=f"Found {len(suggestions)} suggestions", 
                             status_code=200, message_code="OK", 
                             data={"suggestions": suggestions})
        
    except Exception as e:
        return create_response(error=True, message="Autocomplete failed", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))
