from django.urls import path
from .views import frame_detection_view, frame_detection_update_view, frame_detection_delete_view, frame_detection_list_view

urlpatterns = [
    # Frame Detection API endpoints
    path('frame-detection/', frame_detection_view, name='frame_detection'),
    path('frame-detection/update/', frame_detection_update_view, name='frame_detection_update'),
    path('frame-detection/delete/', frame_detection_delete_view, name='frame_detection_delete'),
    path('frame-detection/delete/<str:shelf_id>/', frame_detection_delete_view, name='frame_detection_delete_by_id'),
    path('frame-detection/list/', frame_detection_list_view, name='frame_detection_list'),
    
    # Shelf Configuration aliases (for backward compatibility)
    path('shelf-configuration/', frame_detection_view, name='shelf_configuration'),
    path('shelf-configuration/update/', frame_detection_update_view, name='shelf_configuration_update'),
    path('shelf-configuration/delete/', frame_detection_delete_view, name='shelf_configuration_delete'),
    path('shelf-configuration/delete/<str:shelf_id>/', frame_detection_delete_view, name='shelf_configuration_delete_by_id'),
    path('shelf-configuration/list/', frame_detection_list_view, name='shelf_configuration_list'),
]
