from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import roles_list, delete_user_by_id, frame_detection_view, frame_detection_update_view, frame_detection_delete_view, frame_detection_list_view, add_user_view, edit_user_view
from .auth import login_view, forgot_password_view, reset_password_view, change_password_view, edit_profile_view
from .upload_models_views import create_upload_model_view, edit_upload_model_view, delete_upload_model_view, list_upload_models_view, autocomplete_view
# Create router for ViewSet (removed upload-models registration)
router = DefaultRouter()

urlpatterns = [
    # 1. Login
    path('login/', login_view, name='login'),
    
    # 2. Forgot Password
    path('forget-password/', forgot_password_view, name='forgot_password'),
    
    # 2.1. Reset Password
    path('reset-password/', reset_password_view, name='reset_password'),
    
    # 3. Roles (includes GET, POST, PUT, DELETE for users)
    path('roles/', roles_list, name='roles'),
    
    # 3.1. Add User (separate endpoint)
    path('roles/add/', add_user_view, name='add_user'),
    
    # 3.2. Edit User (separate endpoint)
    path('roles/edit-user/', edit_user_view, name='edit_user'),
    
    # 4. Delete User by ID (URL-based)
    path('roles/delete/<int:user_id>/', delete_user_by_id, name='delete_user_by_id'),
    
    # 5. Change Password
    path('change-password/', change_password_view, name='change_password'),
    
    # 6. Edit Profile
    path('edit-profile/', edit_profile_view, name='edit_profile'),
    
    # 7. Frame Detection
    path('frame-detection/', frame_detection_view, name='frame_detection'),
    
    # 7.2. Frame Detection Update
    path('frame-detection/update/', frame_detection_update_view, name='frame_detection_update'),
    
    # 7.3. Frame Detection Delete
    path('frame-detection/delete/', frame_detection_delete_view, name='frame_detection_delete'),
    
    # 7.3.1. Frame Detection Delete by Shelf ID
    path('frame-detection/delete/<str:shelf_id>/', frame_detection_delete_view, name='frame_detection_delete_by_id'),
    
    # 7.4. Frame Detection List
    path('frame-detection/list/', frame_detection_list_view, name='frame_detection_list'),
    
    # 9. Shelf Configuration (aliases for frame detection)
    path('shelf-configuration/', frame_detection_view, name='shelf_configuration'),
    
    # 9.1. Shelf Configuration Update
    path('shelf-configuration/update/', frame_detection_update_view, name='shelf_configuration_update'),
    
    # 9.2. Shelf Configuration Delete
    path('shelf-configuration/delete/', frame_detection_delete_view, name='shelf_configuration_delete'),
    
    # 9.2.1. Shelf Configuration Delete by Shelf ID
    path('shelf-configuration/delete/<str:shelf_id>/', frame_detection_delete_view, name='shelf_configuration_delete_by_id'),
    
    # 9.3. Shelf Configuration List
    path('shelf-configuration/list/', frame_detection_list_view, name='shelf_configuration_list'),
    
    # 8. Upload Models Create from Static Data
    path('upload-models/', create_upload_model_view, name='create_upload_model'),
    
    # 8.1. Upload Models Edit
    path('upload-models/edit/', edit_upload_model_view, name='edit_upload_model'),
    
    # 8.2. Upload Models Delete by ID
    path('upload-models/delete/<int:model_id>/', delete_upload_model_view, name='delete_upload_model'),
    
    # 8.3. Upload Models List
    path('upload-models/list/', list_upload_models_view, name='list_upload_models'),
    
    # 8.4. Upload Models Autocomplete
    path('upload-models/auto-completed/<str:search_term>/', autocomplete_view, name='autocomplete_upload_models'),
    
 

]
