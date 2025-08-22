from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action, authentication_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.contrib.auth.models import User
from .models import Role
from .serializers import RoleSerializer
from .auth import format_user_data, get_user_role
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

# Helper functions for frame detection
def save_detection_result(output_filename, clinic_name, shelf_name):
    """
    Save detection result image to media folder for review
    Returns: dict with saved file information
    """
    import shutil
    import datetime
    import uuid
    import os
    
    try:
        # Create results directory if it doesn't exist
        results_dir = os.path.join('media', 'detection_results')
        os.makedirs(results_dir, exist_ok=True)
        
        # Generate unique filename with timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = uuid.uuid4().hex[:8]
        result_filename = f"detection_result_{timestamp}_{unique_id}.jpg"
        saved_result_path = os.path.join(results_dir, result_filename)
        
        # Copy the detection result image to media folder
        shutil.copy2(output_filename, saved_result_path)
        
        return {
            "success": True,
            "filename": result_filename,
            "path": saved_result_path,
            "url": f"/media/detection_results/{result_filename}",
            "clinic_name": clinic_name,
            "shelf_name": shelf_name,
            "timestamp": timestamp
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "filename": None,
            "path": None,
            "url": None
        }
def cleanup_temp_files(*file_paths):
    """
    Clean up temporary files safely
    Args: Variable number of file paths to delete
    """
    import os
    
    for file_path in file_paths:
        try:
            if file_path and os.path.exists(file_path):
                os.unlink(file_path)
        except Exception as e:
            # Log error but don't fail the entire operation
            print(f"Warning: Could not delete temp file {file_path}: {str(e)}")

def process_frame_detection(image_file, clinic_name, shelf_name):
    """
    Process frame detection with proper error handling and file management
    Returns: tuple (success, data, error_message)
    """
    try:
        from detect_with_json import detect_frames_with_json
        import tempfile
        import os
        import uuid
        import json
        
        # Generate unique shelf_id for this detection request
        shelf_Id = str(uuid.uuid4())
        
        # Save uploaded image temporarily
        temp_filename = f"temp_upload_{uuid.uuid4().hex}.jpg"
        temp_image_path = os.path.join(os.getcwd(), temp_filename)
        
        # Write uploaded image to temp file
        with open(temp_image_path, 'wb') as temp_file:
            for chunk in image_file.chunks():
                temp_file.write(chunk)
        
        # Use complete detection function with all dependencies
        model_path = "best 1.pt"
        output_filename, json_filename, frames_detected = detect_frames_with_json(
            temp_image_path, model_path, confidence_threshold=0.2, iou_threshold=0.2
        ) 
        # Read the JSON detection data
        with open(json_filename, 'r') as f:
            json_data = json.load(f)
        
        # Clean up temporary file references and add itemCode field
        if isinstance(json_data, dict):
            # Remove temporary file references from detection_summary
            if 'detection_summary' in json_data:
                summary = json_data['detection_summary']
                # Remove temporary file paths
                summary.pop('image_path', None)
                summary.pop('image_name', None)
            
            # Handle case where JSON has a 'frames' key containing the list
            if 'frames' in json_data:
                for frame in json_data['frames']:
                    if isinstance(frame, dict):
                        frame["itemCode"] = None
        elif isinstance(json_data, list):
            # Handle case where JSON is directly a list of frames
            for frame in json_data:
                if isinstance(frame, dict):
                    frame["itemCode"] = None
        
        # Save detection result image for review
        result_info = save_detection_result(output_filename, clinic_name, shelf_name)   
        # Clean up all temporary files
        cleanup_temp_files(temp_image_path, json_filename, output_filename)
        
        # Get current timestamp for updated_date (without microseconds)
        from datetime import datetime
        current_timestamp = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        
        # Prepare response data with unique shelf_id
        response_data = {
            "shelf_Id": shelf_Id,  # Unique identifier for this detection request
            "clinic_name": clinic_name,
            "shelf_name": shelf_name,
            "updated_date": current_timestamp,  # Track when this shelf was last scanned
            "detection_results": json_data
        }  
        # Add result image info if saving was successful
        if result_info["success"]:
            response_data["result_image"] = {
                "filename": result_info["filename"],
                "path": result_info["path"],
                "url": result_info["url"],
                "timestamp": result_info["timestamp"]
            }
        else:
            response_data["result_image_error"] = result_info["error"]
        
        # Store this detection result for the list API
        store_detection_result(response_data.copy())
        
        return True, response_data, None  
    except Exception as e:
        # Clean up files in case of error
        cleanup_temp_files(temp_image_path, json_filename, output_filename)
        return False, None, str(e)

# 4. FRAME DETECTION API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def frame_detection_view(request):
    """
    Frame Detection API
    Required: image file, clinic_name, shelf_name
    """
    # Check required fields
    if 'image' not in request.FILES:
        return create_response(error=True, message="Image file is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please upload an image file")
    
    clinic_name = request.data.get('clinic_name')
    shelf_name = request.data.get('shelf_name')
    
    if not clinic_name:
        return create_response(error=True, message="Clinic name is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide clinic_name")
    
    if not shelf_name:
        return create_response(error=True, message="Shelf name is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide shelf_name")
    
    # Process frame detection
    success, response_data, error_message = process_frame_detection(request.FILES['image'], clinic_name, shelf_name)
    
    if success:
        return create_response(error=False, message="Frame detection completed successfully", status_code=200, 
                             message_code="OK", data=response_data)
    else:
        return create_response(error=True, message="Detection failed", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=error_message)

# 4.2. FRAME DETECTION UPDATE API
@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def frame_detection_update_view(request):
    """Update existing frame detection record"""
    record_id = request.data.get('id')
    clinic_name = request.data.get('clinic_name')
    shelf_name = request.data.get('shelf_name')
    
    if not record_id:
        return create_response(error=True, message="Record ID is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide record ID")
    
    return create_response(error=False, message="Frame detection record updated", status_code=200, 
                         message_code="OK", data={"id": record_id, "clinic_name": clinic_name, "shelf_name": shelf_name})

# 4.3. FRAME DETECTION DELETE API
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def frame_detection_delete_view(request, shelf_id=None):
    """Delete frame detection record by shelf_Id"""
    # Get shelf_id from URL path, query parameters, or request body
    if not shelf_id:
        # Check query parameters first (for ?shelf_Id=xxx)
        shelf_id = request.GET.get('shelf_Id') or request.GET.get('id')
        
        # If not in query params, check request body
        if not shelf_id:
            shelf_id = request.data.get('shelf_Id') or request.data.get('id')
    
    if not shelf_id:
        return create_response(error=True, message="Shelf ID is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide shelf_Id in URL path, query parameter, or request body")
    
    try:
        global DETECTION_RESULTS_STORAGE
        
        # Find and remove the detection result with matching shelf_Id
        initial_count = len(DETECTION_RESULTS_STORAGE)
        DETECTION_RESULTS_STORAGE = [
            result for result in DETECTION_RESULTS_STORAGE 
            if result.get('shelf_Id') != shelf_id
        ]
        
        # Check if any record was deleted
        if len(DETECTION_RESULTS_STORAGE) < initial_count:
            return create_response(error=False, message="Frame detection record deleted successfully", status_code=200, 
                                 message_code="OK", data={"deleted_shelf_id": shelf_id, "remaining_scans": len(DETECTION_RESULTS_STORAGE)})
        else:
            return create_response(error=True, message="Frame detection record not found", status_code=404, 
                                 message_code="NOT_FOUND", error_message=f"No scan found with shelf_Id: {shelf_id}")
    
    except Exception as e:
        return create_response(error=True, message="Failed to delete scan record", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# Global storage for detection results (in-memory)
# In production, this should be stored in a database
DETECTION_RESULTS_STORAGE = []

def store_detection_result(detection_data):
    """Store detection result in global storage"""
    global DETECTION_RESULTS_STORAGE
    DETECTION_RESULTS_STORAGE.append(detection_data)
    # Keep only last 100 results to avoid memory issues
    if len(DETECTION_RESULTS_STORAGE) > 100:
        DETECTION_RESULTS_STORAGE = DETECTION_RESULTS_STORAGE[-100:]

# 4.4. FRAME DETECTION LIST API
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def frame_detection_list_view(request):
    """Get all scanned frame detection results with their detection data (with pagination)"""
    try:
        global DETECTION_RESULTS_STORAGE
        
        # Get pagination parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '')
        sort_field = request.GET.get('sortField', 'updated_date')
        sort_order = request.GET.get('sortOrder', 'desc')
        
        # Always return success, even with empty list
        if not DETECTION_RESULTS_STORAGE:
            return create_response(error=False, message="No data found", status_code=200,
                                 message_code="OK", data={
                                     "scans": [],
                                     "total_scans": 0,
                                     "pagination": {
                                         "page": page,
                                         "limit": limit,
                                         "total": 0,
                                         "pages": 0
                                     }
                                 })
        
        # Start with all results
        filtered_results = DETECTION_RESULTS_STORAGE.copy()
        
        # Apply search filter if provided
        if search:
            filtered_results = [
                result for result in filtered_results
                if (search.lower() in result.get('clinic_name', '').lower() or
                    search.lower() in result.get('shelf_name', '').lower() or
                    search.lower() in result.get('shelf_Id', '').lower())
            ]
        
        # Apply sorting
        sort_fields = {
            'updated_date': 'updated_date',
            'clinic_name': 'clinic_name',
            'shelf_name': 'shelf_name',
            'shelf_Id': 'shelf_Id'
        }
        
        sort_key = sort_fields.get(sort_field, 'updated_date')
        reverse_order = sort_order.lower() == 'desc'
        
        try:
            sorted_results = sorted(filtered_results, 
                                  key=lambda x: x.get(sort_key, ''), reverse=reverse_order)
        except:
            # Fallback to default sorting if there's an error
            sorted_results = sorted(filtered_results, 
                                  key=lambda x: x.get('updated_date', ''), reverse=True)
        
        # Count total after filtering
        total_count = len(sorted_results)
        
        # Apply pagination
        start = (page - 1) * limit
        end = start + limit
        paginated_results = sorted_results[start:end]
        
        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit if total_count > 0 else 0
        
        # Prepare response data
        response_data = {
            "scans": paginated_results,
            "total_scans": total_count,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total_count,
                "pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1
            },
            "latest_scan": sorted_results[0] if sorted_results else None,
            "oldest_scan": sorted_results[-1] if sorted_results else None,
            "filters_applied": {
                "search": search,
                "sort_field": sort_field,
                "sort_order": sort_order
            }
        }
        
        return create_response(error=False, message="Shelf list fetched successfully", status_code=200,
                             message_code="OK", data=response_data)
        
    except Exception as e:
        return create_response(error=True, message="Failed to get scan results", status_code=500,
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

def validate_user_data(username, email, password):
    """Validate required user fields and check for duplicates"""
    if not username or not email or not password:
        return "Missing required fields"
    if User.objects.filter(username=username).exists():
        return "Username already exists"
    if User.objects.filter(email=email).exists():
        return "Email already exists"
    return None

# Helper functions for roles_list optimization
def check_permissions(request, method):
    """Check user permissions for roles operations"""
    if method in ['POST', 'PUT'] and not (request.user.is_staff or request.user.is_superuser):
        return create_response(error=True, message="Permission denied", status_code=403, 
                             message_code="FORBIDDEN", error_message="Only staff/admin can create/update users")
    if method == 'DELETE' and not request.user.is_superuser:
        return create_response(error=True, message="Permission denied", status_code=403, 
                             message_code="FORBIDDEN", error_message="Only superuser can delete users")
    return None

def handle_user_creation(request):
    """Handle POST request for user creation"""
    import uuid
    
    # Auto-generate username and password if not provided
    email = request.data.get('email')
    username = request.data.get('username') or email.split('@')[0] if email else None
    password = request.data.get('password', 'temp123456')
    
    validation_error = validate_user_data(username, email, password)
    if validation_error:
        return create_response(error=True, message=validation_error, status_code=400, 
                             message_code="BAD_REQUEST", error_message=validation_error)
    
    # Handle role mapping
    role = request.data.get('role', 'manager')
    is_staff = role == 'staff' or request.data.get('is_staff', False)
    is_superuser = request.data.get('is_superuser', False)
    
    user = User.objects.create_user(
        username=username, email=email, password=password,
        first_name=request.data.get('first_name', ''), last_name=request.data.get('last_name', ''),
        is_staff=is_staff, is_superuser=is_superuser, is_active=True
    )
    
    # Generate unique ID for response (but keep database ID as integer)
    unique_id = str(uuid.uuid4().hex)[:12]
    
    # Get user data and replace ID with unique ID for response
    user_data = format_user_data(user)
    user_data['id'] = unique_id  # Override the response ID with unique ID
    
    return create_response(error=False, message=f'User "{username}" created successfully', 
                         status_code=201, message_code="CREATED", data=user_data)

def handle_user_update(request):
    """Handle PUT request for user update"""
    user_id = request.data.get('user_id')
    if not user_id:
        return create_response(error=True, message="user_id is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="user_id is required")
    
    try:
        target_user = User.objects.get(id=user_id)
        
        # Update basic fields
        for field in ['email', 'first_name', 'last_name']:
            if field in request.data:
                setattr(target_user, field, request.data[field])
        
        # Only superuser can update permissions
        if request.user.is_superuser:
            for field in ['is_staff', 'is_superuser', 'is_active']:
                if field in request.data:
                    setattr(target_user, field, request.data[field])
        
        target_user.save()
        return create_response(error=False, message=f'User "{target_user.username}" updated successfully',
                             status_code=200, message_code="OK", data=format_user_data(target_user, False))
        
    except User.DoesNotExist:
        return create_response(error=True, message="User not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="User not found")

def handle_user_deletion(request):
    """Handle DELETE request for user deletion"""
    user_id = request.data.get('user_id')
    if not user_id:
        return create_response(error=True, message="user_id is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="user_id is required")
    
    try:
        target_user = User.objects.get(id=user_id)                   
        if target_user.id == request.user.id:
            return create_response(error=True, message="You cannot delete your own account", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="You cannot delete your own account")
        
        username = target_user.username
        target_user.delete()
        return create_response(error=False, message=f'User "{username}" deleted successfully', 
                             status_code=200, message_code="OK")
        
    except User.DoesNotExist:
        return create_response(error=True, message="User not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="User not found")

# 4. ROLES API - Using Django User Model with CRUD operations
@api_view(['GET', 'POST', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def roles_list(request):
    """
    GET: List all users, POST: Create user, PUT: Update user, DELETE: Delete user
    """
    
    if request.method == 'GET':
        # Get query parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        filter_type = request.GET.get('filter', '')
        search = request.GET.get('search', '')
        sort_field = request.GET.get('sortField', 'date_joined')
        sort_order = request.GET.get('sortOrder', 'desc')
        
        # Base query - exclude superusers from roles list
        users = User.objects.filter(is_active=True, is_superuser=False)
        
        # Apply filter (staff/manager)
        if filter_type == 'staff':
            users = users.filter(is_staff=True)
        elif filter_type == 'manager':
            users = users.filter(is_staff=False, is_superuser=False)
        
        # Apply search
        if search:
            users = users.filter(username__icontains=search)
        
        # Count total before pagination
        total_count = users.count()
        
        # Apply sorting
        sort_fields = {'username': 'username', 'email': 'email', 'role': 'is_superuser', 'date_joined': 'date_joined'}
        order_field = sort_fields.get(sort_field, 'username')
        if sort_order == 'desc':
            order_field = f'-{order_field}'
        
        # Apply pagination
        start = (page - 1) * limit
        end = start + limit
        users = users.order_by(order_field)[start:end]
        
        # Format user data
        users_data = []
        for user in users:
            import uuid
            user_data = format_user_data(user)
            user_data['last_login'] = user.last_login.isoformat() if user.last_login else None
            # Override ID with unique ID for consistency
            user_data['id'] = str(uuid.uuid4().hex)[:12]
            users_data.append(user_data)
        
        return create_response(
            error=False, message="Users fetched successfully", status_code=200, message_code="OK",
            data={
                'users': {'count': len(users_data), 'data': users_data},
                'pagination': {'page': page, 'limit': limit, 'total': total_count, 'pages': (total_count + limit - 1) // limit},
                'permissions': {
                    'can_create_user': request.user.is_staff or request.user.is_superuser,
                    'can_edit_user': request.user.is_staff or request.user.is_superuser,
                    'can_delete_user': request.user.is_superuser
                },
                'debug_info': {
                    'filter_applied': filter_type,
                    'search_applied': search,
                    'total_active_users': User.objects.filter(is_active=True).count()
                }
            }
        )
    
    # Check permissions for POST, PUT, DELETE operations
    permission_check = check_permissions(request, request.method)
    if permission_check:
        return permission_check
    
    try:
        if request.method == 'POST':
            return handle_user_creation(request)
        elif request.method == 'PUT':
            return handle_user_update(request)
        elif request.method == 'DELETE':
            return handle_user_deletion(request)
            
    except Exception as e:
        return create_response(error=True, message=f"Failed to {request.method.lower()} user", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# ADD USER API - Separate endpoint for adding users
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_user_view(request):
    """
    Add User API
    Required fields: username, email, password
    Optional fields: first_name, last_name, is_staff, is_superuser
    """
    # Check permissions
    if not (request.user.is_staff or request.user.is_superuser):
        return create_response(error=True, message="Permission denied", status_code=403, 
                             message_code="FORBIDDEN", error_message="Only staff/admin can create users")
    
    try:
        return handle_user_creation(request)
    except Exception as e:
        return create_response(error=True, message="Failed to create user", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# EDIT USER API - Separate endpoint for editing users
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_user_view(request):
    """
    Edit User API
    Required field: user_id
    Optional fields: first_name, last_name, is_staff, is_superuser
    """
    user_id = request.data.get('user_id')
    if not user_id:
        return create_response(error=True, message="user_id is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="Please provide user_id")
    
    try:
        target_user = User.objects.get(id=user_id)
        
        # Update basic fields
        for field in ['first_name', 'last_name']:
            if field in request.data:
                setattr(target_user, field, request.data[field])
        
        # Handle role field
        if 'role' in request.data:
            role = request.data['role']
            if role == 'staff':
                target_user.is_staff = True
                target_user.is_superuser = False
            elif role == 'manager':
                target_user.is_staff = False
                target_user.is_superuser = False
        
        # Only superuser can update permissions directly
        if request.user.is_superuser:
            for field in ['is_staff', 'is_superuser', 'is_active']:
                if field in request.data:
                    setattr(target_user, field, request.data[field])
        
        target_user.save()
        return create_response(error=False, message=f'User "{target_user.username}" updated successfully',
                             status_code=200, message_code="OK", data=format_user_data(target_user, False))
        
    except User.DoesNotExist:
        return create_response(error=True, message="User not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="User not found")
    except Exception as e:
        return create_response(error=True, message="Failed to update user", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

# Simple Delete User by ID in URL
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_user_by_id(request, user_id):
    if not request.user.is_superuser:
        return create_response(error=True, message="Permission denied", status_code=403, 
                             message_code="FORBIDDEN", error_message="Only superusers can delete users")
    
    try:
        user = User.objects.get(id=user_id)
        username = user.username
        user.delete()
        return create_response(error=False, message=f"User '{username}' deleted successfully", status_code=200, 
                             message_code="OK", data={"deleted_user_id": user_id, "deleted_username": username})
    except User.DoesNotExist:
        return create_response(error=True, message="User not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="User with this ID does not exist")
    except Exception as e:
        return create_response(error=True, message="Failed to delete user", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))
