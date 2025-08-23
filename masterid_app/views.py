from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.db.models import Q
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

# SEARCH UPLOAD MODEL FROM STATIC FILE API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_upload_model_view(request):
    """
    Search upload model data from static JSON file
    Required: item_code, brand (search parameters)
    Returns: Matching data from static test data file
    """
    try:
        # Load static data from JSON file (same as list endpoint)
        import os
        static_file_path = os.path.join(os.path.dirname(__file__), 'Helper', 'static_test_data.json')
        
        try:
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames_data = static_data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Static data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="static_test_data.json file missing")
        except json.JSONDecodeError:
            return create_response(error=True, message="Invalid JSON in static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="JSON parsing error")
        
        # DEBUG: Print all incoming data
        print("=== DEBUG: Request Data ===")
        print("Content-Type:", request.content_type)
        print("request.data:", dict(request.data))
        print("request.POST:", dict(request.POST))
        print("Raw request.data keys:", list(request.data.keys()))
        print("=========================")
        
        # Get search parameters from request data (try both sources)
        item_code = request.data.get('item_code') or request.POST.get('item_code')
        brand = request.data.get('brand') or request.POST.get('brand')
        
        print(f"Search parameters - item_code: '{item_code}', brand: '{brand}'")
        
        # Validate mandatory search fields with helpful error messages
        if not item_code:
            return create_response(
                error=True, 
                message="item_code is required", 
                status_code=400, 
                message_code="BAD_REQUEST", 
                error_message="item_code field is mandatory for search. Optional details will also show this one",
                data={
                    "required_fields": ["item_code", "brand"],
                    "optional_fields": ["name", "description", "price", "dynamicAttributes"],
                    "received_data": dict(request.data)
                }
            )
        
        if not brand:
            return create_response(
                error=True, 
                message="brand is required", 
                status_code=400, 
                message_code="BAD_REQUEST", 
                error_message="brand field is mandatory for search. Optional details will also show this one",
                data={
                    "required_fields": ["item_code", "brand"],
                    "optional_fields": ["name", "description", "price", "dynamicAttributes"],
                    "received_data": dict(request.data)
                }
            )
        
        # Search for matching records in static data
        matching_frames = []
        
        for frame in frames_data:
            frame_item_code = str(frame.get('item_code', '')).lower()
            frame_brand = str(frame.get('brand', '')).lower()
            search_item_code = str(item_code).lower()
            search_brand = str(brand).lower()
            
            # Check for exact match or partial match
            if (search_item_code in frame_item_code or frame_item_code in search_item_code) and \
               (search_brand in frame_brand or frame_brand in search_brand):
                matching_frames.append(frame)
        
        if not matching_frames:
            return create_response(
                error=True, 
                message=f"No upload models found matching item_code '{item_code}' and brand '{brand}'", 
                status_code=404, 
                message_code="NOT_FOUND", 
                error_message="No matching records in static data file"
            )
        
        return create_response(
            error=False, 
            message=f"Found {len(matching_frames)} matching upload model(s)", 
            status_code=200, 
            message_code="OK", 
            data=matching_frames
        )
        
    except Exception as e:
        return create_response(error=True, message="Failed to search upload models", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# EDIT UPLOAD MODEL API
@api_view(['PUT', 'PATCH', 'POST'])
@permission_classes([IsAuthenticated])
def edit_upload_model_view(request):
    """
    Edit upload model in static JSON file
    Required: item_code
    Optional: name, description, price, dynamic attributes
    """
    try:
        # Load static data from JSON file
        import os
        static_file_path = os.path.join(os.path.dirname(__file__), 'Helper', 'static_test_data.json')
        
        try:
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames_data = static_data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Static data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="static_test_data.json file missing")
        except json.JSONDecodeError:
            return create_response(error=True, message="Invalid JSON in static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="JSON parsing error")
        
        # Get item_code from request data
        item_code = request.data.get('item_code')
        
        if not item_code:
            return create_response(error=True, message="item_code is required", 
                                 status_code=400, message_code="BAD_REQUEST", 
                                 error_message="item_code field is mandatory for editing")
        
        # Find the item to edit
        item_found = False
        updated_frames_data = []
        
        for frame in frames_data:
            if str(frame.get('item_code')) == str(item_code):
                item_found = True
                
                # Update basic fields if provided
                if 'description' in request.data:
                    frame['description'] = request.data['description']
                if 'price' in request.data:
                    try:
                        frame['price'] = str(float(request.data['price'])) if request.data['price'] else frame.get('price', '0.00')
                    except (ValueError, TypeError):
                        frame['price'] = frame.get('price', '0.00')
                
                # Process dynamic attributes from form data
                dynamic_attributes = []
                index = 0
                
                # Extract dynamic attributes from form data format
                while f'dynamicAttributes[{index}].label' in request.data:
                    label = request.data.get(f'dynamicAttributes[{index}].label')
                    value = request.data.get(f'dynamicAttributes[{index}].value')
                    
                    if label and value:
                        dynamic_attributes.append({
                            "label": label,
                            "value": value
                        })
                    index += 1
                
                # Add dynamic attributes to frame if any were found
                if dynamic_attributes:
                    frame['dynamic_attributes'] = dynamic_attributes
            
            updated_frames_data.append(frame)
        
        if not item_found:
            return create_response(error=True, message=f"Upload model with item_code '{item_code}' not found", 
                                 status_code=404, message_code="NOT_FOUND", 
                                 error_message="Model does not exist in static data")
        
        # Save updated data back to JSON file
        static_data['frames_data'] = updated_frames_data
        
        try:
            with open(static_file_path, 'w') as file:
                json.dump(static_data, file, indent=2)
        except Exception as e:
            return create_response(error=True, message="Failed to save updated data", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message=f"File write error: {str(e)}")
        
        # Find and return the updated item
        updated_item = None
        for frame in updated_frames_data:
            if str(frame.get('item_code')) == str(item_code):
                updated_item = frame
                break
        
        return create_response(error=False, message=f"Upload model '{item_code}' updated successfully", 
                             status_code=200, message_code="OK", data=updated_item)
        
    except Exception as e:
        return create_response(error=True, message="Failed to update upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# DELETE UPLOAD MODEL API
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_upload_model_view(request, model_id):
    """
    Delete upload model from static JSON file by item_code
    URL parameter: model_id (treated as item_code)
    """
    try:
        # Load static data from JSON file
        import os
        static_file_path = os.path.join(os.path.dirname(__file__), 'Helper', 'static_test_data.json')
        
        try:
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames_data = static_data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Static data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="static_test_data.json file missing")
        except json.JSONDecodeError:
            return create_response(error=True, message="Invalid JSON in static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="JSON parsing error")
        
        # Find and remove the item with matching item_code
        item_to_delete = None
        updated_frames_data = []
        
        for frame in frames_data:
            if str(frame.get('item_code')) == str(model_id):
                item_to_delete = frame
            else:
                updated_frames_data.append(frame)
        
        if not item_to_delete:
            return create_response(error=True, message=f"Upload model with item_code '{model_id}' not found", 
                                 status_code=404, message_code="NOT_FOUND", 
                                 error_message="Item does not exist in static data")
        
        # Update the static data file
        updated_static_data = {"frames_data": updated_frames_data}
        
        try:
            with open(static_file_path, 'w') as file:
                json.dump(updated_static_data, file, indent=2)
        except Exception as write_error:
            return create_response(error=True, message="Failed to update static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message=f"Write error: {str(write_error)}")
        
        return create_response(error=False, message=f"Upload model '{model_id}' deleted successfully", 
                             status_code=200, message_code="OK", 
                             data={
                                 "deleted_id": item_to_delete.get('id'),
                                 "deleted_item_code": model_id,
                                 "deleted_item": item_to_delete
                             })
        
    except Exception as e:
        return create_response(error=True, message="Failed to delete upload model", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# LIST UPLOAD MODELS API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_upload_models_view(request):
    """
    List upload models from static JSON file with pagination and filtering
    Query parameters:
    - page: Page number (default: 1)
    - limit: Items per page (default: 10)
    - search: Search in item_code, brand, name (optional)
    - category: Filter by category (optional)
    - brand: Filter by brand (optional)
    """
    try:
        # Load static data from JSON file
        import os
        static_file_path = os.path.join(os.path.dirname(__file__), 'Helper', 'static_test_data.json')
        
        try:
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames_data = static_data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Static data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="static_test_data.json file missing")
        except json.JSONDecodeError:
            return create_response(error=True, message="Invalid JSON in static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="JSON parsing error")
        
        # Get query parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '').lower()
        category = request.GET.get('category', '').lower()
        brand = request.GET.get('brand', '').lower()
        
        # Validate pagination parameters
        if page < 1:
            page = 1
        if limit < 1:
            limit = 10
        if limit > 100:  # Prevent excessive load
            limit = 100
        
        # Filter data based on query parameters
        filtered_data = []
        
        for frame in frames_data:
            # Convert frame data to lowercase for case-insensitive search
            frame_item_code = str(frame.get('item_code', '')).lower()
            frame_brand = str(frame.get('brand', '')).lower()
            frame_name = str(frame.get('name', '')).lower()
            frame_category = str(frame.get('category', '')).lower()
            
            # Apply search filter (searches in item_code, brand, name)
            if search and not (search in frame_item_code or search in frame_brand or search in frame_name):
                continue
            
            # Apply category filter
            if category and category not in frame_category:
                continue
                
            # Apply brand filter
            if brand and brand not in frame_brand:
                continue
            
            filtered_data.append(frame)
        
        # Count total after filtering
        total_count = len(filtered_data)
        total_pages = (total_count + limit - 1) // limit if total_count > 0 else 0
        
        # Apply pagination
        start = (page - 1) * limit
        end = start + limit
        paginated_data = filtered_data[start:end]
        
        # Prepare pagination info
        pagination_info = {
            'page': page,
            'limit': limit,
            'total': total_count,
            'pages': total_pages,
            'has_next': page < total_pages,
            'has_previous': page > 1,
            'next_page': page + 1 if page < total_pages else None,
            'previous_page': page - 1 if page > 1 else None
        }
        
        # Prepare filters applied info
        filters_applied = {
            'search': request.GET.get('search', ''),
            'category': request.GET.get('category', ''),
            'brand': request.GET.get('brand', '')
        }
        
        return create_response(
            error=False, 
            message=f"Found {total_count} frames, showing page {page} of {total_pages}", 
            status_code=200, 
            message_code="OK",
            data={
                'frames': {
                    'count': len(paginated_data), 
                    'data': paginated_data
                },
                'pagination': pagination_info,
                'filters_applied': filters_applied
            }
        )
        
    except ValueError as ve:
        return create_response(error=True, message="Invalid pagination parameters", status_code=400, 
                             message_code="BAD_REQUEST", error_message=f"Invalid page or limit value: {str(ve)}")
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
        
        static_file_path = os.path.join(settings.BASE_DIR, 'masterid_app', 'Helper', 'static_test_data.json')
        
        suggestions = []
        
        # Check if static file exists
        if os.path.exists(static_file_path):
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames = static_data.get('frames_data', [])
                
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
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def auto_completed_upload_models(request):
    """
    Auto-complete upload models from static JSON file
    Query parameter: itemCode (minimum 2 characters)
    """
    try:
        # Get the itemCode parameter from query params
        param = request.GET.get('itemCode', '')
        
        # Validate minimum 2 characters
        if len(param) < 2:
            return create_response(
                error=True, 
                message='itemCode parameter must be at least 2 characters long', 
                status_code=400,
                message_code="BAD_REQUEST",
                error_message='itemCode parameter must be at least 2 characters long'
            )
        
        # Load static data from JSON file
        import os
        static_file_path = os.path.join(os.path.dirname(__file__), 'Helper', 'static_test_data.json')
        
        try:
            with open(static_file_path, 'r') as file:
                static_data = json.load(file)
                frames_data = static_data.get('frames_data', [])
        except FileNotFoundError:
            return create_response(error=True, message="Static data file not found", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="static_test_data.json file missing")
        except json.JSONDecodeError:
            return create_response(error=True, message="Invalid JSON in static data file", status_code=500, 
                                 message_code="INTERNAL_SERVER_ERROR", error_message="JSON parsing error")
        
        # Filter frames based on the parameter (case-insensitive search)
        matching_frames = []
        param_lower = param.lower()
        
        for frame in frames_data:
            # Search in item_code, brand, name, category
            if (param_lower in str(frame.get('item_code', '')).lower() or
                param_lower in str(frame.get('brand', '')).lower() or
                param_lower in str(frame.get('name', '')).lower() or
                param_lower in str(frame.get('category', '')).lower()):
                matching_frames.append(frame)
        
        return create_response(
            error=False,
            message=f"Auto-completed results fetched successfully. Found {len(matching_frames)} matches.",
            status_code=200,
            message_code="OK",
            data={
                'results': matching_frames,
                'count': len(matching_frames),
                'search_term': param
            }
        )
        
    except Exception as e:
        return create_response(error=True, message="Failed to fetch auto-completed results", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))