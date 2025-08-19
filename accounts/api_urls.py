from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import login_view, roles_list, UploadModelViewSet

# Create router for ViewSets
router = DefaultRouter()
router.register(r'upload-models', UploadModelViewSet, basename='upload-models')

urlpatterns = [
    # 1. Login
    path('login/', login_view, name='login'),
    
    # 2. Roles 
    path('roles/', roles_list, name='roles'),
    
    # 3. Upload Models - Using ViewSet with router
    path('', include(router.urls)),
]
