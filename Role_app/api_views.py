from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action, authentication_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.contrib.auth.models import User
from .models import Role
from .serializers import RoleSerializer
import json
import uuid
from django.db.models import Q
# Global mapping to store user_id -> database_id relationships
USER_ID_MAPPING = {}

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

# Helper functions for user data formatting (moved from Auntheaction_app)
def get_user_role(user):
    """Determine user role based on permissions"""
    if user.is_superuser:
        return "admin"
    elif user.is_staff:
        return "staff"
    else:
        return "manager"

def format_user_data(user, include_date=True):
    """Format user data for response"""
    data = {
        'user_id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'role': get_user_role(user)
    }
    
    if include_date:
        data['date_joined'] = user.date_joined.isoformat()
    return data

# Helper functions for user validation
def validate_user_data(username, email, password):
    """Validate user data before creation"""
    if not username or not email:
        return "Username and email are required"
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
    USER_ID_MAPPING[unique_id] = user.id  # Store mapping
    
    # Get user data and replace user_id with unique ID for response
    user_data = format_user_data(user)
    user_data['user_id'] = unique_id  # Override the response user_id with unique ID
    
    return create_response(error=False, message=f'User "{username}" created successfully', 
                         status_code=201, message_code="CREATED", data=user_data)

def handle_user_update(request):
    """Handle PUT request for user update"""
    user_id = request.data.get('user_id')
    if not user_id:
        return create_response(error=True, message="user_id is required", status_code=400, 
                             message_code="BAD_REQUEST", error_message="user_id is required")
    
    try:
        # Get database ID from mapping first
        if user_id in USER_ID_MAPPING:
            db_id = USER_ID_MAPPING[user_id]
            target_user = User.objects.get(id=db_id)
        else:
            return create_response(error=True, message="User ID not found in mapping", status_code=404, 
                                 message_code="NOT_FOUND", error_message="User ID not found or session expired")
        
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
        # Get database ID from mapping first
        if user_id in USER_ID_MAPPING:
            db_id = USER_ID_MAPPING[user_id]
            target_user = User.objects.get(id=db_id)
        else:
            return create_response(error=True, message="User ID not found in mapping", status_code=404, 
                                 message_code="NOT_FOUND", error_message="User ID not found or session expired")
                                 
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
            user_data = format_user_data(user)
            user_data['last_login'] = user.last_login.isoformat() if user.last_login else None
            # Generate unique ID and store mapping
            unique_id = str(uuid.uuid4().hex)[:12]
            USER_ID_MAPPING[unique_id] = user.id  # Store mapping
            user_data['user_id'] = unique_id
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
        # Get database ID from mapping first
        if user_id in USER_ID_MAPPING:
            db_id = USER_ID_MAPPING[user_id]
            target_user = User.objects.get(id=db_id)
        else:
            return create_response(error=True, message="User ID not found in mapping", status_code=404, 
                                 message_code="NOT_FOUND", error_message="User ID not found or session expired")
        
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

# Simple Delete User by ID in URL (now accepts unique user_id)
@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_user_by_id(request, user_id):
    """
    Delete user by unique user_id
    URL: /api/v1/roles/roles/delete/<user_id>/
    """
    if not request.user.is_superuser:
        return create_response(error=True, message="Permission denied", status_code=403, 
                             message_code="FORBIDDEN", error_message="Only superusers can delete users")
    
    try:
        # Get database ID from mapping
        if user_id in USER_ID_MAPPING:
            db_id = USER_ID_MAPPING[user_id]
            user = User.objects.get(id=db_id)
            username = user.username
            user.delete()
            # Remove from mapping after deletion
            del USER_ID_MAPPING[user_id]
            return create_response(error=False, message=f"User '{username}' deleted successfully", status_code=200, 
                                 message_code="OK", data={"deleted_user_id": user_id, "deleted_username": username})
        else:
            return create_response(error=True, message="User ID not found in mapping", status_code=404, 
                                 message_code="NOT_FOUND", error_message="User ID not found or session expired")
    except User.DoesNotExist:
        return create_response(error=True, message="User not found", status_code=404, 
                             message_code="NOT_FOUND", error_message="User with this ID does not exist")
    except Exception as e:
        return create_response(error=True, message="Failed to delete user", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))

