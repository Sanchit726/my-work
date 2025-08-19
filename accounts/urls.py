# Web interface URLs removed - API-only backend
# API endpoints are available at /api/v1/accounts/
# See API_DOCUMENTATION.md for complete API reference

from django.urls import path
from .views import api_info

urlpatterns = [
    path('', api_info, name='accounts_api_info'),
]
