from django.urls import path
from .api_views import roles_list, delete_user_by_id, add_user_view, edit_user_view
urlpatterns = [
    # Roles (includes GET, POST, PUT, DELETE for users)
    path('roles/', roles_list, name='roles_list'),
    
    # Add User (separate endpoint)
    path('roles/add/', add_user_view, name='add_user'),
    
    # Edit User (separate endpoint)
    path('roles/edit-user/', edit_user_view, name='edit_user'),
    
    # Delete User by ID (URL-based) - now accepts string user_id
    path('roles/delete/<str:user_id>/', delete_user_by_id, name='delete_user_by_id'),

]

