from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # New Rental Flow
    path('rental/new/', views.new_rental_search, name='new_rental_search'),
    path('rental/new/select/', views.new_rental_select, name='new_rental_select'),
    path('rental/new/confirm/', views.new_rental_confirm, name='new_rental_confirm'),
    
    # Rental Management
    path('rental/<int:rental_id>/extend/', views.extend_rental, name='extend_rental'),
    path('rental/<int:rental_id>/return/', views.return_rental, name='return_rental'),
    path('rentals/', views.rental_list, name='rental_list'),
    
    # Student Detail
    path('student/<int:student_id>/', views.student_detail, name='student_detail'),
]
