from django.urls import path
from .auth import login_view, forgot_password_view, reset_password_view, change_password_view, edit_profile_view

urlpatterns = [
    # 1. Login
    path('login/', login_view, name='auth_login'),
    
    # 2. Forgot Password
    path('forget-password/', forgot_password_view, name='auth_forgot_password'),
    
    # 3. Reset Password
    path('reset-password/', reset_password_view, name='auth_reset_password'),
    
    # 4. Change Password
    path('change-password/', change_password_view, name='auth_change_password'),
    
    # 5. Edit Profile
    path('edit-profile/', edit_profile_view, name='auth_edit_profile'),
]
