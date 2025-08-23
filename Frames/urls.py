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
            '1_login': '/api/v1/auth/login/',
            '2_forgot_password': '/api/v1/auth/forget-password/',
            '3_reset_password': '/api/v1/auth/reset-password/',
            '4_change_password': '/api/v1/auth/change-password/',
            '5_edit_profile': '/api/v1/auth/edit-profile/',
            '6_roles': '/api/v1/roles/roles/',
            '7_add_user': '/api/v1/roles/roles/add/',
            '8_edit_user': '/api/v1/roles/roles/edit-user/',
            '9_delete_user': '/api/v1/roles/roles/delete/<user_id>/',
            '10_upload_models': '/api/v1/masterid/upload-models/',
            '11_edit_upload_model': '/api/v1/masterid/upload-models/edit/',
            '12_delete_upload_model': '/api/v1/masterid/upload-models/delete/<model_id>/',
            '13_list_upload_models': '/api/v1/masterid/upload-models/list/',
            '14_autocomplete': '/api/v1/masterid/upload-models/auto-completed/<search_term>/',
            '15_frame_detection': '/api/v1/detection/frame-detection/',
            '16_frame_detection_update': '/api/v1/detection/frame-detection/update/',
            '17_frame_detection_delete': '/api/v1/detection/frame-detection/delete/',
            '18_frame_detection_list': '/api/v1/detection/frame-detection/list/',
        },
        'authentication': 'JWT Token required for protected endpoints',
        'protected_endpoints': ['change-password', 'edit-profile', 'roles', 'masterid', 'detection']
    })

urlpatterns = [
    path('', api_root),
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('Auntheaction_app.urls')),
    path('api/v1/roles/', include('Role_app.urls')),
    path('api/v1/masterid/', include('masterid_app.urls')),  # Master ID and upload models
    path('api/v1/detection/', include('detection_app.urls')),  # Frame detection functionality
    # Add this to existing urlpatterns
    path('api/v1/brand/', include('Brand_app.urls')),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
