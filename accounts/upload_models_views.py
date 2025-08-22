from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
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
        else:
            # Fallback to POST data for form submissions
            item_code = (request.POST.get('item_code') or 
                        request.POST.get('Item_code') or 
                        request.POST.get('ITEM_CODE') or
                        request.POST.get('itemCode'))
            brand = (request.POST.get('brand') or 
                    request.POST.get('Brand') or 
                    request.POST.get('BRAND'))
        
        # If the values are lists (from form data), get the first item
        if isinstance(item_code, list) and item_code:
            item_code = item_code[0]
        if isinstance(brand, list) and brand:
            brand = brand[0]
        
        # Debug: Let's see all the data being received
        debug_info = {
            "request_data_keys": list(request.data.keys()) if hasattr(request, 'data') else [],
            "request_data_values": dict(request.data) if hasattr(request, 'data') else {},
            "request_post_keys": list(request.POST.keys()) if hasattr(request, 'POST') else [],
            "request_post_values": dict(request.POST) if hasattr(request, 'POST') else {},
            "content_type": getattr(request, 'content_type', 'unknown'),
            "method": request.method
        }
        
        if not item_code or not brand:
            return create_response(error=True, message="Item code and brand are mandatory", status_code=400,
                                 message_code="BAD_REQUEST", error_message="Please provide both item_code and brand",
                                 data={
                                     "required_fields": ["item_code", "brand"],
                                     "optional_fields": ["name", "description", "category", "price", "image", "excel_file"]
                                 })
        
        # Load static test data
        json_path = os.path.join(os.path.dirname(__file__), 'static_test_data.json')
        with open(json_path, 'r') as f:
            static_data = json.load(f)
        
        # Find matching data
        matching_frame = None
        for frame in static_data['frames_data']:
            if frame['item_code'] == item_code and frame['brand'] == brand:
                matching_frame = frame
                break
        
        if not matching_frame:
            return create_response(error=True, message=f"No data found for item_code '{item_code}' and brand '{brand}'",
                                 status_code=404, message_code="NOT_FOUND",
                                 error_message="Please check item_code and brand combination",
                                 data={"searched_for": {"item_code": item_code, "brand": brand},
                                       "available_combinations": [{"item_code": f['item_code'], "brand": f['brand']} for f in static_data['frames_data'][:5]]})
        
        # Return matching data
        return create_response(error=False, message="Upload model data found successfully", status_code=200,
                             message_code="OK", data=matching_frame)
        
    except Exception as e:
        return create_response(error=True, message="Failed to process request", status_code=500,
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# EDIT UPLOAD MODEL API

# Helper functions for UploadModelViewSet
def validate_upload_data(item_code, brand, is_header_request=False):
    """Validate mandatory fields for upload model"""
    if not item_code:
        return create_response(error=True, message="Item code is mandatory", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide item_code (format: 001, 002, 003, etc.)",
                             data={"required_fields": ["item_code", "brand"], 
                                   "optional_fields": ["id", "category", "name", "description", "price", "image", "excel_file"]})
    
    if not brand:
        return create_response(error=True, message="Brand is mandatory", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide brand to create upload model",
                             data={"required_fields": ["item_code", "brand"], 
                                   "optional_fields": ["id", "category", "name", "description", "price", "image", "excel_file"]})
    
    if not item_code.isdigit() or len(item_code) != 3:
        return create_response(error=True, message="Invalid item code format", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Item code must be a 3-digit number (001, 002, 003, etc.)",
                             data={"provided": item_code, "expected_format": "001, 002, 003, etc."})
    
    # For header requests (retrieve mode), if item exists, return the existing data
    if is_header_request:
        try:
            existing_upload = UploadModel.objects.get(item_code=item_code)
            return create_response(error=False, message=f'Upload model "{item_code}" found successfully', 
                                 status_code=200, message_code="OK", 
                                 data={
                                     'id': existing_upload.id,
                                     'item_code': existing_upload.item_code,
                                     'brand': existing_upload.brand,
                                     'name': existing_upload.name,
                                     'description': existing_upload.description,
                                     'category': existing_upload.category,
                                     'price': str(existing_upload.price),
                                     'upload_date': existing_upload.upload_date.isoformat()
                                 })
        except UploadModel.DoesNotExist:
            return create_response(error=True, message=f'Item code "{item_code}" not found', status_code=404, 
                                 message_code="NOT_FOUND", error_message="Item code does not exist in the database")
    
    # For JSON requests (create mode), check if item already exists
    if UploadModel.objects.filter(item_code=item_code).exists():
        return create_response(error=True, message=f'Item code "{item_code}" already exists', status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please use a unique item_code")
    
    return None

def validate_custom_id(custom_id):
    """Validate custom ID if provided"""
    if custom_id and UploadModel.objects.filter(id=custom_id).exists():
        return create_response(error=True, message=f'ID "{custom_id}" already exists', status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please use a unique ID or let the system auto-generate one")
    return None

def prepare_upload_data(request):
    """Extract and prepare upload data from request"""
    # Check if data is coming from headers (retrieve mode) or JSON body (create mode)
    item_code_from_header = request.headers.get('item_code') or request.headers.get('Item-Code') or request.headers.get('ITEM_CODE')
    brand_from_header = request.headers.get('brand') or request.headers.get('Brand') or request.headers.get('BRAND')
    
    return {
        'item_code': item_code_from_header or request.data.get('item_code'),
        'brand': brand_from_header or request.data.get('brand'),
        'name': request.data.get('name', ''),
        'description': request.data.get('description', ''),
        'price': request.data.get('price'),
        'category': request.data.get('category', 'Eyewear'),
        'custom_id': request.data.get('id'),
        'image': request.FILES.get('image'),
        'excel_file': request.FILES.get('excel_file'),
        'is_header_request': bool(item_code_from_header or brand_from_header)  # Flag to indicate header-based request
    }

def create_file_info(upload_model, request):
    """Create file information for response"""
    file_info = {}
    if upload_model.image:
        file_info['image'] = {
            'name': upload_model.image.name,
            'size': upload_model.image.size,
            'url': request.build_absolute_uri(upload_model.image.url)
        }
    
    if upload_model.excel_file:
        file_info['excel_file'] = {
            'name': upload_model.excel_file.name,
            'size': upload_model.excel_file.size,
            'url': request.build_absolute_uri(upload_model.excel_file.url)
        }
    
    return file_info

def create_upload_response_data(upload_model, file_info):
    """Create response data for successful upload"""
    response_data = {
        "id": upload_model.id,
        "item_code": upload_model.item_code,
        "brand": upload_model.brand,
        "name": upload_model.name or f"Product {upload_model.item_code}",
        "description": upload_model.description or f"Description for {upload_model.brand} {upload_model.item_code}",
        "category": upload_model.category,
        "price": str(upload_model.price) if upload_model.price else "0.00",
        "upload_date": upload_model.upload_date.isoformat()
    }
    
    if file_info:
        response_data["files"] = file_info
    
    return response_data

# Helper function for ViewSet disabled methods
def method_not_allowed_response(method_name):
    """Create standardized method not allowed response"""
    return create_response(
        error=True, message=f"{method_name} method not allowed", status_code=405, message_code="METHOD_NOT_ALLOWED",
        error_message="This endpoint only supports POST method for creating upload models",
        data={"allowed_methods": ["POST"], "required_fields": ["item_code", "brand"], 
              "optional_fields": ["id", "category", "name", "description", "price", "image", "excel_file"]}
    )

# EDIT UPLOAD MODEL API
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_upload_model_view(request):
    """
    Edit Upload Model API
    Required field: item_code (to identify the model to edit)
    Optional fields: name, description, category, price, color, size, or any dynamic attributes
    """
    try:
        # Get item_code to identify which model to edit
        item_code = request.data.get('item_code')
        if not item_code:
            return create_response(error=True, message="Item code is required", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Please provide item_code to identify the model to edit",
                                 data={"required_fields": ["item_code"], 
                                       "optional_fields": ["name", "description", "category", "price", "color", "size", "dynamic_attributes"]})
        
        # Find the upload model
        try:
            upload_model = UploadModel.objects.get(item_code=item_code)
        except UploadModel.DoesNotExist:
            return create_response(error=True, message=f"Upload model with item code '{item_code}' not found", 
                                 status_code=404, message_code="NOT_FOUND", 
                                 error_message="No upload model exists with this item code")
        
        # Check if user has permission to edit (owner or superuser)
        if upload_model.uploaded_by != request.user and not request.user.is_superuser:
            return create_response(error=True, message="Permission denied", status_code=403, 
                                 message_code="FORBIDDEN", 
                                 error_message="You can only edit upload models that you created")
        
        # Track changes for response
        changes_made = {}
        
        # Update basic fields
        if 'name' in request.data:
            old_value = upload_model.name
            upload_model.name = request.data['name']
            changes_made['name'] = {'old': old_value, 'new': upload_model.name}
        
        if 'description' in request.data:
            old_value = upload_model.description
            upload_model.description = request.data['description']
            changes_made['description'] = {'old': old_value, 'new': upload_model.description}
        
        if 'category' in request.data:
            old_value = upload_model.category
            upload_model.category = request.data['category']
            changes_made['category'] = {'old': old_value, 'new': upload_model.category}
        
        if 'price' in request.data:
            old_value = str(upload_model.price) if upload_model.price else None
            upload_model.price = request.data['price']
            changes_made['price'] = {'old': old_value, 'new': str(upload_model.price)}
        
        # Handle dynamic attributes (color, size, etc.)
        dynamic_attrs = upload_model.dynamic_attributes or {}
        
        # Common attributes that can be updated
        updatable_attributes = ['color', 'size', 'material', 'style', 'gender', 'age_group', 'frame_type']
        
        for attr in updatable_attributes:
            if attr in request.data:
                old_value = dynamic_attrs.get(attr)
                dynamic_attrs[attr] = request.data[attr]
                changes_made[attr] = {'old': old_value, 'new': request.data[attr]}
        
        # Handle custom dynamic attributes
        if 'dynamic_attributes' in request.data:
            custom_attrs = request.data['dynamic_attributes']
            if isinstance(custom_attrs, dict):
                for key, value in custom_attrs.items():
                    old_value = dynamic_attrs.get(key)
                    dynamic_attrs[key] = value
                    changes_made[f'custom_{key}'] = {'old': old_value, 'new': value}
        
        # Update dynamic attributes
        upload_model.dynamic_attributes = dynamic_attrs
        
        # Save the model
        upload_model.save()
        
        # Prepare response data
        response_data = {
            "id": upload_model.id,
            "item_code": upload_model.item_code,
            "brand": upload_model.brand,
            "name": upload_model.name,
            "description": upload_model.description,
            "category": upload_model.category,
            "price": str(upload_model.price) if upload_model.price else "0.00",
            "dynamic_attributes": upload_model.dynamic_attributes,
            "changes_made": changes_made,
            "updated_by": request.user.username,
            "last_modified": upload_model.last_modified.isoformat()
        }
        
        changes_count = len(changes_made)
        message = f"Upload model '{item_code}' updated successfully ({changes_count} change{'s' if changes_count != 1 else ''} made)"
        
        return create_response(error=False, message=message, status_code=200, 
                             message_code="OK", data=response_data)
        
    except json.JSONDecodeError as e:
        return create_response(error=True, message="Failed to edit upload model", status_code=400, 
                             message_code="BAD_REQUEST", error_message=f"JSON parse error - {str(e)}")
    except Exception as e:
        return create_response(error=True, message="Failed to edit upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# Global storage for deleted static data items (in-memory)
DELETED_STATIC_ITEMS = set()

# DELETE UPLOAD MODEL BY ID API
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_upload_model_view(request, model_id):
    """
    Delete Upload Model by ID (works with static data IDs 1-15)
    URL parameter: model_id
    """
    try:
        global DELETED_STATIC_ITEMS
        
        # First try database
        try:
            upload_model = UploadModel.objects.get(id=model_id)
            if upload_model.uploaded_by != request.user and not request.user.is_superuser:
                return create_response(error=True, message="Permission denied", status_code=403, 
                                     message_code="FORBIDDEN", error_message="You can only delete your own upload models")
            
            item_code = upload_model.item_code
            brand = upload_model.brand
            upload_model.delete()
            
            return create_response(error=False, message=f"Upload model '{item_code}' deleted successfully", 
                                 status_code=200, message_code="OK", 
                                 data={"deleted_id": model_id, "item_code": item_code, "brand": brand, "source": "database"})
        
        except UploadModel.DoesNotExist:
            # Check static data for IDs 1-15
            import os
            static_data_path = os.path.join(os.path.dirname(__file__), 'static_test_data.json')
            
            with open(static_data_path, 'r') as f:
                data = json.load(f)
                frames_data = data.get('frames_data', [])
            
            # Find matching frame
            for frame in frames_data:
                if frame['id'] == int(model_id):
                    # Add to deleted items set
                    DELETED_STATIC_ITEMS.add(int(model_id))
                    
                    return create_response(error=False, message=f"Static frame '{frame['item_code']}' deleted successfully", 
                                         status_code=200, message_code="OK", 
                                         data={"deleted_id": model_id, "item_code": frame['item_code'], "brand": frame['brand'], "source": "static_data"})
            
            return create_response(error=True, message="Upload model not found", status_code=404, 
                                 message_code="NOT_FOUND", error_message="No upload model exists with this ID")
        
    except Exception as e:
        return create_response(error=True, message="Failed to delete upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# LIST UPLOAD MODELS API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_upload_models_view(request):
    """
    List all Upload Models with pagination, search, and sorting
    Shows all items that have been added through upload-models endpoint + static test data
    
    Query parameters:
    - page: Page number (default: 1)
    - limit: Items per page (default: 10, max: 100)
    - search: Search term for item_code, brand, name, description
    - sortField: Field to sort by (item_code, brand, name, category, price, upload_date)
    - sortOrder: asc or desc (default: desc for upload_date, asc for others)
    """
    try:
        import os
        
        # Get pagination parameters
        page = int(request.GET.get('page', 1))
        limit = min(int(request.GET.get('limit', 10)), 100)  # Max 100 items per page
        search = request.GET.get('search', '').strip()
        sort_field = request.GET.get('sortField', 'upload_date')
        sort_order = request.GET.get('sortOrder', 'desc' if sort_field == 'upload_date' else 'asc')
        
        # Validate pagination parameters
        if page < 1:
            page = 1
        if limit < 1:
            limit = 10
            
        # Get all upload models (optionally filter by current user)
        if request.user.is_superuser:
            upload_models = UploadModel.objects.all().order_by('-upload_date')
        else:
            upload_models = UploadModel.objects.filter(uploaded_by=request.user).order_by('-upload_date')
        
        models_list = []
        
        # Add database records
        for model in upload_models:
            model_data = {
                "id": model.id,
                "item_code": model.item_code,
                "brand": model.brand,
                "name": model.name,
                "description": model.description,
                "category": model.category,
                "price": str(model.price) if model.price else "0.00",
                "dynamic_attributes": model.dynamic_attributes,
                "uploaded_by": model.uploaded_by.username,
                "upload_date": model.upload_date.isoformat(),
                "last_modified": model.last_modified.isoformat(),
                "is_active": model.is_active,
                "source": "database"
            }
            
            # Add file info if available
            if model.image:
                model_data["image_url"] = model.image.url
            if model.excel_file:
                model_data["excel_url"] = model.excel_file.url
                
            models_list.append(model_data)
        
        # Add static test data (excluding deleted items)
        static_data_path = os.path.join(os.path.dirname(__file__), 'static_test_data.json')
        try:
            with open(static_data_path, 'r') as f:
                data = json.load(f)
                frames_data = data.get('frames_data', [])
                
                for frame in frames_data:
                    # Skip deleted static items
                    if frame['id'] not in DELETED_STATIC_ITEMS:
                        models_list.append({
                            "id": frame['id'],
                            "item_code": frame['item_code'],
                            "brand": frame['brand'],
                            "name": frame['name'],
                            "description": frame['description'],
                            "category": frame['category'],
                            "price": frame['price'],
                            "dynamic_attributes": {},
                            "uploaded_by": "static_data",
                            "upload_date": "2025-08-21T00:00:00.000000+00:00",
                            "last_modified": "2025-08-21T00:00:00.000000+00:00",
                            "is_active": True,
                            "source": "static_test_data"
                        })
        except FileNotFoundError:
            pass  # If static data file doesn't exist, just show database records
        
        # Apply search filter if provided
        if search:
            search_lower = search.lower()
            filtered_list = []
            for model in models_list:
                if (search_lower in model['item_code'].lower() or
                    search_lower in model['brand'].lower() or
                    search_lower in model['name'].lower() or
                    search_lower in model['description'].lower() or
                    search_lower in model['category'].lower()):
                    filtered_list.append(model)
            models_list = filtered_list
        
        # Apply sorting
        reverse_sort = sort_order.lower() == 'desc'
        valid_sort_fields = ['item_code', 'brand', 'name', 'category', 'price', 'upload_date', 'id']
        
        if sort_field in valid_sort_fields:
            if sort_field == 'price':
                # Convert price to float for proper numeric sorting
                models_list.sort(key=lambda x: float(x['price']) if x['price'].replace('.', '').isdigit() else 0, reverse=reverse_sort)
            else:
                models_list.sort(key=lambda x: x.get(sort_field, ''), reverse=reverse_sort)
        
        # Calculate pagination
        total_items = len(models_list)
        total_pages = (total_items + limit - 1) // limit  # Ceiling division
        start_index = (page - 1) * limit
        end_index = start_index + limit
        
        # Get items for current page
        paginated_models = models_list[start_index:end_index]
        
        # Prepare pagination metadata
        pagination_info = {
            "current_page": page,
            "total_pages": total_pages,
            "total_items": total_items,
            "items_per_page": limit,
            "has_next": page < total_pages,
            "has_previous": page > 1,
            "start_index": start_index + 1 if total_items > 0 else 0,
            "end_index": min(end_index, total_items)
        }
        
        # Add search and sort info if applied
        filter_info = {}
        if search:
            filter_info["search_term"] = search
            filter_info["search_applied"] = True
        if sort_field != 'upload_date' or sort_order != 'desc':
            filter_info["sort_field"] = sort_field
            filter_info["sort_order"] = sort_order
        
        response_data = {
            "pagination": pagination_info,
            "models": paginated_models
        }
        
        if filter_info:
            response_data["filters"] = filter_info
        
        message = f"Found {total_items} upload models"
        if search:
            message += f" matching '{search}'"
        
        return create_response(error=False, message=message, 
                             status_code=200, message_code="OK", data=response_data)
        
    except Exception as e:
        return create_response(error=True, message="Failed to retrieve upload models", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# AUTOCOMPLETE API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def autocomplete_view(request, search_term):
    """
    Autocomplete API for item codes using static test data
    Query parameter: q (search term)
    Example: /upload-models/auto-completed/01/
    """
    try:
        import os
        
        query = search_term.strip()
        
        
        
        # Load static test data
        static_data_path = os.path.join(os.path.dirname(__file__), 'static_test_data.json')
        
        try:
            with open(static_data_path, 'r') as f:
                data = json.load(f)
                frames_data = data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Test data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="Static test data file is missing")
        
        # Filter data based on query (search in item_code)
        suggestions = []
        for frame in frames_data:
            if query.lower() in frame['item_code'].lower():
                suggestions.append({
                    "id": frame['id'],
                    "item_code": frame['item_code'],
                    "brand": frame['brand'],
                    "name": frame['name'],
                    "description": frame['description'],
                    "category": frame['category'],
                    "price": frame['price']
                })
        
        # Limit to 10 results
        suggestions = suggestions[:10]
        
        return create_response(error=False, message=f"Found {len(suggestions)} suggestions", 
                             status_code=200, message_code="OK", 
                             data={"suggestions": suggestions})
        
    except Exception as e:
        return create_response(error=True, message="Autocomplete failed", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))
    
