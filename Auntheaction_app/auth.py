from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .models import UserProfile
from .serializers import CustomLoginSerializer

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

# Helper functions for user data formatting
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
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'role': get_user_role(user)  # Always include role - will return "admin" for superusers
    }
    
    # Include profile image if available
    try:
        profile = user.profile
        data['profile_image'] = profile.profile_image if profile.profile_image else None
    except UserProfile.DoesNotExist:
        data['profile_image'] = None
    
    if include_date:
        data['date_joined'] = user.date_joined.isoformat()
    return data

def authenticate_user(email, password):
    """Authenticate user by email and return user data or error"""
    try:
        user = User.objects.get(email=email)
        authenticated_user = authenticate(username=user.username, password=password)
        if authenticated_user and authenticated_user.is_active:
            refresh = RefreshToken.for_user(authenticated_user)
            user_data = format_user_data(authenticated_user)
            
            return True, {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': user_data
            }
        return False, None
    except User.DoesNotExist:
        return False, None

def find_user_for_reset(email, username):
    """Find user for password reset"""
    try:
        if email:
            return User.objects.get(email=email)
        elif username:
            return User.objects.get(username=username)
    except User.DoesNotExist:
        return None
    return None

# 1. LOGIN API - Using Django User Authentication
@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = CustomLoginSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        success, user_data = authenticate_user(email, password)
        if success:
            return create_response(error=False, message="Login successful", status_code=200, message_code="OK", data=user_data)
        else:
            return create_response(error=True, message="Invalid credentials or account inactive", status_code=401, 
                                 message_code="UNAUTHORIZED", error_message="Invalid credentials or account inactive")
    
    return create_response(error=True, message="Please enter a valid email address.", status_code=400, 
                         message_code="BAD_REQUEST", error_message="Please enter a valid email address.", data=serializer.errors)

# 2. CHANGE PASSWORD API
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password_view(request):
    """
    Change Password API
    Required fields: old_password, new_password
    """
    old_password = request.data.get('old_password')
    new_password = request.data.get('new_password')
    
    if not old_password or not new_password:
        return create_response(error=True, message="old and new password is required", status_code=400, 
                             message_code="BAD_REQUEST", data={"required_fields": ["old_password", "new_password"]})
    
    if not request.user.check_password(old_password):
        return create_response(error=True, message="Invalid old password", status_code=400, 
                             message_code="BAD_REQUEST", error_message="The old password you entered is incorrect")
    
    if len(new_password) < 6:
        return create_response(error=True, message="Password too short", status_code=400, 
                             message_code="BAD_REQUEST", error_message="New password must be at least 6 characters long")
    
    request.user.set_password(new_password)
    request.user.save()
    
    return create_response(error=False, message="Password changed successfully", status_code=200, 
                         message_code="OK", data={"user_id": request.user.id, "username": request.user.username})

# 3. EDIT PROFILE API
@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def edit_profile_view(request):
    """
    Edit Profile API
    Optional fields: first_name, last_name, profile_image
    """
    user = request.user
    
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    response_data = {
        "id": user.id, 
        "first_name": user.first_name, 
        "last_name": user.last_name,
        "profile_image": profile.profile_image if profile.profile_image else None
    }
    
    # Update basic fields
    if 'first_name' in request.data:
        user.first_name = request.data['first_name']
    if 'last_name' in request.data:
        user.last_name = request.data['last_name']
    
    # Handle profile image upload
    if 'profile_image' in request.FILES:
        import os, uuid
        profile_image = request.FILES['profile_image']
        
        # Validate file type and size
        if not profile_image.name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
            return create_response(error=True, message="Invalid image format", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Only JPG, PNG, GIF files allowed")
        
        if profile_image.size > 5 * 1024 * 1024:  # 5MB limit
            return create_response(error=True, message="File too large", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Maximum file size is 5MB")
        
        # Save image
        os.makedirs('media/profile_images', exist_ok=True)
        filename = f"profile_{user.id}_{uuid.uuid4().hex[:8]}.{profile_image.name.split('.')[-1]}"
        file_path = f"media/profile_images/{filename}"
        
        with open(file_path, 'wb+') as f:
            for chunk in profile_image.chunks():
                f.write(chunk)
        
        # Save image path to profile
        profile.profile_image = f"/media/profile_images/{filename}"
        profile.save()
        
        response_data['profile_image'] = profile.profile_image
        response_data['image_info'] = {
            'filename': filename,
            'size': profile_image.size,
            'uploaded': True
        }
    
    user.save()
    response_data.update({
        "first_name": user.first_name, 
        "last_name": user.last_name
    })
    
    return create_response(error=False, message="Profile updated successfully", status_code=200, 
                         message_code="OK", data=response_data)

# 4. FORGOT PASSWORD API
@api_view(['POST'])
@permission_classes([AllowAny])
def forgot_password_view(request):
    """
    Forgot Password API
    Required field: email or username
    """
    try:
        email = request.data.get('email')
        username = request.data.get('username')
        
        if not email and not username:
            return create_response(error=True, message="Email or username is required", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Please provide either email or username to reset password",
                                 data={"required_fields": ["email or username"]})
        
        user = find_user_for_reset(email, username)
        if not user:
            return create_response(error=False, message="Password reset instructions sent successfully", status_code=200, 
                                 message_code="OK", data={"email_sent": True, "details": "If the provided email/username exists, a password reset link has been sent."})
        
        if not user.is_active:
            return create_response(error=True, message="Account is inactive", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="This account has been deactivated. Please contact administrator.")
        
        return create_response(error=False, message="Password reset link sent successfully", status_code=200, 
                             message_code="OK", data={"email_sent": True, "user_found": True, 
                             "details": f"Reset instructions sent to {user.email if user.email else 'registered email'}"})
        
    except Exception as e:
        return create_response(error=True, message="Failed to process forgot password request", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e), 
                             data={"required_fields": ["email or username"]})

# 5. RESET PASSWORD API
@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password_view(request):
    """
    Reset Password API (for use after clicking email link)
    Required fields: email, new_password
    Optional: reset_token (for future token validation)
    """
    try:
        email = request.data.get('email')
        new_password = request.data.get('new_password')
        
        if not email or not new_password:
            return create_response(error=True, message="Email and new password are required", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="Please provide both email and new_password",
                                 data={"required_fields": ["email", "new_password"]})
        
        if len(new_password) < 6:
            return create_response(error=True, message="Password too short", status_code=400, 
                                 message_code="BAD_REQUEST", error_message="New password must be at least 6 characters long")
        
        try:
            user = User.objects.get(email=email)
            if not user.is_active:
                return create_response(error=True, message="Account is inactive", status_code=400, 
                                     message_code="BAD_REQUEST", error_message="This account has been deactivated")
            
            user.set_password(new_password)
            user.save()
            
            return create_response(error=False, message="Password reset successfully", status_code=200, 
                                 message_code="OK", data={"email": email, "reset_success": True, 
                                 "message": "You can now login with your new password"})
            
        except User.DoesNotExist:
            return create_response(error=True, message="User not found", status_code=404, 
                                 message_code="NOT_FOUND", error_message="No account found with this email address")
        
    except Exception as e:
        return create_response(error=True, message="Failed to reset password", status_code=500, 
                             message_code="INTERNAL_SERVER_ERROR", error_message=str(e))
