from django.urls import path
from .views import create_upload_model_view, edit_upload_model_view, delete_upload_model_view, list_upload_models_view, auto_completed_upload_models

urlpatterns = [
    # Upload Models Create from Static Data
    path('upload-models/', create_upload_model_view, name='create_upload_model'),
    
    # Upload Models Edit
    path('upload-models/edit/', edit_upload_model_view, name='edit_upload_model'),
    
    # Upload Models Delete by item_code
    path('upload-models/delete/<str:model_id>/', delete_upload_model_view, name='delete_upload_model'),
    
    # Upload Models List
    path('upload-models/list/', list_upload_models_view, name='list_upload_models'),
    
    # Upload Models Autocomplete
    path('upload-models/auto-completed/', auto_completed_upload_models, name='auto_completed_upload_models'),

]
