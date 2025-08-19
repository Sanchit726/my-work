from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .models import Role, UploadModel
from .serializers import (
    RoleSerializer, 
    UploadModelSerializer, CustomLoginSerializer
)

# 1. LOGIN API - Using Django User Authentication
@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    serializer = CustomLoginSerializer(data=request.data)
    if serializer.is_valid():
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        user = authenticate(username=username, password=password)
        if user and user.is_active:
            refresh = RefreshToken.for_user(user)
            return Response({
                'success': True,
                'message': 'Login successful',
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'date_joined': user.date_joined.isoformat()
                }
            })
        else:
            return Response({
                'error': 'Invalid credentials or account inactive'
            }, status=status.HTTP_401_UNAUTHORIZED)
    
    return Response({
        'error': 'Invalid input',
        'details': serializer.errors
    }, status=status.HTTP_400_BAD_REQUEST)

# 2. ROLES API - Using Django User Model with CRUD operations
@api_view(['GET', 'POST', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def roles_list(request):
    """
    GET: List all roles and users
    POST: Create new user (Admin only)
    PUT: Update user (Admin only) 
    DELETE: Delete user (Admin only)
    """
    
    if request.method == 'GET':
        # List all roles
        roles = Role.objects.all().order_by('id')
        roles_serializer = RoleSerializer(roles, many=True)
        
        # List all users using Django User model
        users = User.objects.filter(is_active=True).order_by('username')
        users_data = []
        
        for user in users:
            user_data = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'is_active': user.is_active,
                'date_joined': user.date_joined.isoformat(),
                'last_login': user.last_login.isoformat() if user.last_login else None
            }
            users_data.append(user_data)
        
        return Response({
            'success': True,
            'message': 'Data retrieved successfully',
            'roles': roles_serializer.data,
            'users': {
                'count': len(users_data),
                'data': users_data
            },
            'permissions': {
                'can_create_user': request.user.is_staff or request.user.is_superuser,
                'can_edit_user': request.user.is_staff or request.user.is_superuser,
                'can_delete_user': request.user.is_superuser
            }
        }, status=status.HTTP_200_OK)
    
    elif request.method == 'POST':
        # Create new user - Only staff/admin can create users
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({
                'error': 'Permission denied',
                'message': 'Only staff/admin can create users'
            }, status=status.HTTP_403_FORBIDDEN)
        
        try:
            # Extract user data
            username = request.data.get('username')
            email = request.data.get('email')
            password = request.data.get('password')
            first_name = request.data.get('first_name', '')
            last_name = request.data.get('last_name', '')
            is_staff = request.data.get('is_staff', False)
            is_superuser = request.data.get('is_superuser', False)
            
            # Validation
            if not username or not email or not password:
                return Response({
                    'error': 'Missing required fields',
                    'required_fields': ['username', 'email', 'password']
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if username already exists
            if User.objects.filter(username=username).exists():
                return Response({
                    'error': 'Username already exists'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Check if email already exists
            if User.objects.filter(email=email).exists():
                return Response({
                    'error': 'Email already exists'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Create user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                is_staff=is_staff,
                is_superuser=is_superuser
            )
            
            return Response({
                'success': True,
                'message': f'User "{username}" created successfully',
                'data': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'is_active': user.is_active,
                    'date_joined': user.date_joined.isoformat()
                }
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                'error': 'Failed to create user',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    elif request.method == 'PUT':
        # Update user - Only staff/admin can update users
        if not (request.user.is_staff or request.user.is_superuser):
            return Response({
                'error': 'Permission denied',
                'message': 'Only staff/admin can update users'
            }, status=status.HTTP_403_FORBIDDEN)
        
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({
                'error': 'user_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            target_user = User.objects.get(id=user_id)
            
            # Update fields if provided
            if 'email' in request.data:
                target_user.email = request.data['email']
            if 'first_name' in request.data:
                target_user.first_name = request.data['first_name']
            if 'last_name' in request.data:
                target_user.last_name = request.data['last_name']
            if 'is_staff' in request.data and request.user.is_superuser:
                target_user.is_staff = request.data['is_staff']
            if 'is_superuser' in request.data and request.user.is_superuser:
                target_user.is_superuser = request.data['is_superuser']
            if 'is_active' in request.data and request.user.is_superuser:
                target_user.is_active = request.data['is_active']
            
            target_user.save()
            
            return Response({
                'success': True,
                'message': f'User "{target_user.username}" updated successfully',
                'data': {
                    'id': target_user.id,
                    'username': target_user.username,
                    'email': target_user.email,
                    'first_name': target_user.first_name,
                    'last_name': target_user.last_name,
                    'is_staff': target_user.is_staff,
                    'is_superuser': target_user.is_superuser,
                    'is_active': target_user.is_active
                }
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    elif request.method == 'DELETE':
        # Delete user - Only superuser can delete users
        if not request.user.is_superuser:
            return Response({
                'error': 'Permission denied',
                'message': 'Only superuser can delete users'
            }, status=status.HTTP_403_FORBIDDEN)
        
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({
                'error': 'user_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            target_user = User.objects.get(id=user_id)
            
            # Prevent self-deletion
            if target_user.id == request.user.id:
                return Response({
                    'error': 'You cannot delete your own account'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            username = target_user.username
            target_user.delete()
            
            return Response({
                'success': True,
                'message': f'User "{username}" deleted successfully'
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({
                'error': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)

# 3. UPLOAD MODELS API - Using REST Framework ViewSet
class UploadModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for CRUD operations on UploadModel
    Supports: Create, Read, Update, Delete
    """
    queryset = UploadModel.objects.all()
    serializer_class = UploadModelSerializer
    permission_classes = [IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        """
        Create upload model with mandatory item_code and brand validation
        Optional fields: id, category, name, description, price, dynamic_attributes
        """
        try:
            # Extract mandatory fields
            item_code = request.data.get('item_code')
            brand = request.data.get('brand')
            
            # Extract optional fields
            custom_id = request.data.get('id')  # Optional custom ID
            category = request.data.get('category')  # Optional category
            name = request.data.get('name', '')
            description = request.data.get('description', '')
            price = request.data.get('price')
            dynamic_attributes = request.data.get('dynamic_attributes', {})
            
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
            upload_data = {
                'item_code': item_code,
                'brand': brand,
                'name': name,
                'description': description,
                'price': price,
                'dynamic_attributes': dynamic_attributes
            }
            
            # Add category if provided, otherwise use default
            if category:
                upload_data['category'] = category
            else:
                upload_data['category'] = 'Eyewear'  # Default category
            
            # Create the upload model
            serializer = self.get_serializer(data=upload_data)
            if serializer.is_valid():
                # Save with custom ID if provided
                if custom_id:
                    upload_model = serializer.save(uploaded_by=request.user, id=custom_id)
                else:
                    upload_model = serializer.save(uploaded_by=request.user)
                
                # Generate response in the required format
                response_data = {
                    "count": 1,
                    "next": None,
                    "previous": None,
                    "results": [{
                        "id": upload_model.id,
                        "item_code": upload_model.item_code,
                        "brand": upload_model.brand,
                        "name": upload_model.name or f"Product {upload_model.item_code}",
                        "description": upload_model.description or f"Description for {upload_model.brand} {upload_model.item_code}",
                        "category": upload_model.category,
                        "price": str(upload_model.price) if upload_model.price else "0.00",
                        "dynamic_attributes": upload_model.dynamic_attributes or {},
                        "uploaded_by": upload_model.uploaded_by.username,
                        "upload_date": upload_model.upload_date.isoformat()
                    }]
                }
                
                return Response(response_data, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'error': 'Validation failed',
                    'details': serializer.errors,
                    'required_fields': ['item_code', 'brand'],
                    'optional_fields': ['id', 'category', 'name', 'description', 'price', 'dynamic_attributes']
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            return Response({
                'error': 'Failed to create upload model',
                'details': str(e),
                'required_fields': ['item_code', 'brand']
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def list(self, request, *args, **kwargs):
        """Custom list response with count, next, previous, results format"""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        
        # Transform data to show actual uploaded data
        results = []
        for item in serializer.data:
            result_item = {
                "id": item['id'],
                "item_code": item['item_code'],
                "brand": item['brand'],
                "name": item['name'] or f"Product {item['item_code']}",
                "description": item['description'] or f"Description for {item['brand']} {item['item_code']}",
                "category": item['category'] or "Eyewear",
                "price": str(item['price']) if item['price'] else "0.00",
                "dynamic_attributes": item['dynamic_attributes'] or {},
                "uploaded_by": item['uploaded_by'],
                "upload_date": item['upload_date']
            }
            results.append(result_item)
        
        return Response({
            "count": len(results),
            "next": None,
            "previous": None,
            "results": results
        })
    
    def update(self, request, *args, **kwargs):
        """Update upload model"""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Check if item_code is being changed and if it already exists
        new_item_code = request.data.get('item_code')
        if new_item_code and new_item_code != instance.item_code:
            if UploadModel.objects.filter(item_code=new_item_code).exists():
                return Response({
                    'error': f'Item code "{new_item_code}" already exists',
                    'message': 'Please use a unique item_code'
                }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            upload_model = serializer.save()
            
            return Response({
                'success': True,
                'message': f'Upload model "{upload_model.item_code}" updated successfully',
                'data': {
                    "id": upload_model.id,
                    "item_code": upload_model.item_code,
                    "brand": upload_model.brand,
                    "name": upload_model.name,
                    "description": upload_model.description,
                    "category": upload_model.category,
                    "price": str(upload_model.price) if upload_model.price else "0.00",
                    "dynamic_attributes": upload_model.dynamic_attributes or {},
                    "uploaded_by": upload_model.uploaded_by.username,
                    "upload_date": upload_model.upload_date.isoformat()
                }
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'error': 'Validation failed',
                'details': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def destroy(self, request, *args, **kwargs):
        """Delete upload model"""
        instance = self.get_object()
        item_code = instance.item_code
        instance.delete()
        
        return Response({
            'success': True,
            'message': f'Upload model "{item_code}" deleted successfully'
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def my_uploads(self, request):
        """Get uploads for the current user only"""
        user_uploads = UploadModel.objects.filter(uploaded_by=request.user)
        serializer = self.get_serializer(user_uploads, many=True)
        
        results = []
        for item in serializer.data:
            result_item = {
                "id": item['id'],
                "item_code": item['item_code'],
                "brand": item['brand'],
                "name": item['name'] or f"Product {item['item_code']}",
                "description": item['description'] or f"Description for {item['brand']} {item['item_code']}",
                "category": item['category'] or "Eyewear",
                "price": str(item['price']) if item['price'] else "0.00",
                "dynamic_attributes": item['dynamic_attributes'] or {},
                "uploaded_by": item['uploaded_by'],
                "upload_date": item['upload_date']
            }
            results.append(result_item)
        
        return Response({
            "count": len(results),
            "next": None,
            "previous": None,
            "results": results,
            "message": f"Found {len(results)} uploads by {request.user.username}"
        })
