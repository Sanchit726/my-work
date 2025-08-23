from django.urls import path
from . import views

urlpatterns = [
    path('brands/add/', views.add_brand, name='add_brand'),
    path('brands/delete/<uuid:brand_id>/', views.delete_brand, name='delete_brand'),
    path('brands/list/', views.list_brands, name='list_brands'),
    path('brands/search/', views.search_brands, name='search_brands'), 
    
]