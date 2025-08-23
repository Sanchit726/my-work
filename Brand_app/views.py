from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .serializers import BrandSerializer
from .models import Brand

# Helper function for standardized API responses
def create_response(error=False, message="", status_code=200, message_code="OK", data=None, error_message=None):
    """
    Create standardized API response format
    """
    response_data = {
        "error": error,
        "message": message,
        "statusCode": status_code,
        "messageCode": message_code,
        "data": data if data is not None else ({} if not error else [])
    }
    
    # Add errorMessage field only for error responses
    if error and error_message:
        response_data["errorMessage"] = error_message
    
    return Response(response_data, status=status_code)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_brand(request):
    """
    Add new brand
    Required: brand_name
    Optional: brand_image
    """
    try:
        serializer = BrandSerializer(data=request.data)
        if serializer.is_valid():
            brand = serializer.save()
            
            # Format response data
            response_data = {
                "id": str(brand.id),
                "brand_name": brand.brand_name,
                "brand_image": brand.brand_image.url if brand.brand_image else None,
                "created_at": brand.created_at.isoformat(),
                "updated_at": brand.updated_at.isoformat()
            }
            
            return create_response(
                error=False,
                message=f"Brand '{brand.brand_name}' added successfully",
                status_code=201,
                message_code="CREATED",
                data=response_data
            )
        else:
            # Handle validation errors
            error_details = []
            for field, errors in serializer.errors.items():
                for error in errors:
                    error_details.append(f"{field}: {error}")
            
            return create_response(
                error=True,
                message="Validation failed",
                status_code=400,
                message_code="BAD_REQUEST",
                data=serializer.errors,
                error_message="; ".join(error_details)
            )
            
    except Exception as e:
        return create_response(
            error=True,
            message="Failed to add brand",
            status_code=500,
            message_code="INTERNAL_SERVER_ERROR",
            error_message=str(e)
        )

@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_brand(request, brand_id):
    """
    Delete brand by ID
    """
    try:
        brand = Brand.objects.get(id=brand_id)
        brand_name = brand.brand_name
        brand.delete()
        
        return create_response(
            error=False,
            message=f"Brand '{brand_name}' deleted successfully",
            status_code=200,
            message_code="OK",
            data={"deleted_brand_id": str(brand_id)}
        )
        
    except Brand.DoesNotExist:
        return create_response(
            error=True,
            message="Brand not found",
            status_code=404,
            message_code="NOT_FOUND",
            error_message=f"Brand with ID '{brand_id}' does not exist"
        )
    except Exception as e:
        return create_response(
            error=True,
            message="Failed to delete brand",
            status_code=500,
            message_code="INTERNAL_SERVER_ERROR",
            error_message=str(e)
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_brands(request):
    """
    List all brands with pagination and search functionality
    Query parameters:
    - page: Page number (default: 1)
    - limit: Items per page (default: 10)
    - search: Search in brand_name (optional)
    """
    try:
        # Get query parameters
        page = int(request.GET.get('page', 1))
        limit = int(request.GET.get('limit', 10))
        search = request.GET.get('search', '').strip()
        
        # Validate pagination parameters
        if page < 1:
            page = 1
        if limit < 1:
            limit = 10
        if limit > 100:  # Prevent excessive load
            limit = 100
        
        # Get all brands
        brands_query = Brand.objects.all()
        
        # Apply search filter if provided
        if search:
            brands_query = brands_query.filter(brand_name__icontains=search)
        
        # Order by created_at (newest first)
        brands_query = brands_query.order_by('-created_at')
        
        # Get total count
        total_count = brands_query.count()
        total_pages = (total_count + limit - 1) // limit if total_count > 0 else 0
        
        # Apply pagination
        start = (page - 1) * limit
        end = start + limit
        brands = brands_query[start:end]
        
        # Serialize the data
        serializer = BrandSerializer(brands, many=True)
        
        # Prepare pagination info
        pagination_info = {
            'page': page,
            'limit': limit,
            'total': total_count,
            'pages': total_pages,
            'has_next': page < total_pages,
            'has_previous': page > 1,
            'next_page': page + 1 if page < total_pages else None,
            'previous_page': page - 1 if page > 1 else None
        }
        
        return Response({
            'error': False,
            'message': f'Found {total_count} brands, showing page {page} of {total_pages}',
            'statusCode': 200,
            'messageCode': 'OK',
            'data': {
                'brands': {
                    'count': len(serializer.data),
                    'data': serializer.data
                },
                'pagination': pagination_info,
                'filters_applied': {
                    'search': search
                }
            }
        }, status=status.HTTP_200_OK)
        
    except ValueError as ve:
        return Response({
            'error': True,
            'message': 'Invalid pagination parameters',
            'statusCode': 400,
            'messageCode': 'BAD_REQUEST',
            'errorMessage': f'Invalid page or limit value: {str(ve)}'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({
            'error': True,
            'message': 'Failed to fetch brands',
            'statusCode': 500,
            'messageCode': 'INTERNAL_SERVER_ERROR',
            'errorMessage': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_brands(request):
    # Get the search query parameter
    query = request.GET.get('query', '').strip()
    
    # Validate minimum 3 characters
    if len(query) < 3:
        return Response({
            "error": True,
            "message": "Search query must be at least 3 characters long",
            "statusCode": 400,
            "messageCode": "BAD_REQUEST",
            "data": {
                "suggestions": [],
                "count": 0,
                "search_term": query,
                "min_characters_required": 3
            }
        }, status=400)
    
    # Search brands that match the query
    brands = Brand.objects.filter(
        brand_name__icontains=query
    ).values('id', 'brand_name', 'brand_image')
    
    # Format the response for dropdown
    suggestions = []
    for brand in brands:
        suggestions.append({
            "id": str(brand['id']),
            "brand_name": brand['brand_name'],
            "brand_image": brand['brand_image'],
            "display_text": brand['brand_name']  # For dropdown display
        })
    
    return Response({
        "error": False,
        "message": f"Found {len(suggestions)} matching brands",
        "statusCode": 200,
        "messageCode": "OK",
        "data": {
            "suggestions": suggestions,
            "count": len(suggestions),
            "search_term": query,
            "min_characters_required": 3
        }
    }, status=200)