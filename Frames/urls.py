"""
Simple Django API with 3 endpoints only
"""

from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from django.conf import settings
from django.conf.urls.static import static

def api_root(request):
    """Root API endpoint"""
    return JsonResponse({
        'message': 'Django REST API - Complete Backend',
        'version': 'v1',
        'endpoints': {
            '1_login': '/api/v1/accounts/login/',
            '2_forgot_password': '/api/v1/accounts/forget-password/',
            '3_users_roles': '/api/v1/accounts/roles/',
            '4_update_users': '/api/v1/accounts/roles/update-users/',
            '5_delete_user': '/api/v1/accounts/roles/delete/<user_id>/',
            '6_upload_models': '/api/v1/accounts/upload-models/'
        },
        'authentication': 'JWT Token required for protected endpoints',
        'protected_endpoints': ['roles', 'upload-models']
    })

urlpatterns = [
    path('', api_root),
    path('admin/', admin.site.urls),
    path('api/v1/accounts/', include('accounts.api_urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
