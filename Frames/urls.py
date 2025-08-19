"""
Simple Django API with 3 endpoints only
"""

from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def api_root(request):
    """Root API endpoint"""
    return JsonResponse({
        'message': 'Clean Django API - 3 Endpoints Only',
        'endpoints': {
            '1_login': '/api/v1/accounts/login/',
            '2_roles': '/api/v1/accounts/roles/',
            '3_upload_models': '/api/v1/accounts/upload-models/'
        }
    })

urlpatterns = [
    path('', api_root),
    path('admin/', admin.site.urls),
    path('api/v1/accounts/', include('accounts.api_urls')),
]
