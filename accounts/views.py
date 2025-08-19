# Web interface views removed - API-only backend
# All functionality moved to api_views.py

from django.http import JsonResponse

def api_info(request):
    """Information endpoint redirecting to API documentation"""
    return JsonResponse({
        'message': 'Web interface disabled. Use REST API endpoints.',
        'api_endpoints': {
            'login': '/api/v1/accounts/login/',
            'users': '/api/v1/accounts/users/',
            'profile': '/api/v1/accounts/profile/',
            'roles': '/api/v1/accounts/roles/',
            'permissions': '/api/v1/accounts/permissions/',
        },
        'documentation': 'See API_DOCUMENTATION.md in project root',
        'postman_guide': 'See API_TEST.md for Postman testing guide'
    })

