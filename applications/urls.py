from django.urls import path
from . import views

urlpatterns = [
    path('', views.application_list, name='application_list'),
    path('add/', views.application_create, 
    name='application_create'),
    path('kanban/', views.application_kanban, name='application_kanban'),
    path('<int:pk>/update_status', views.update_application_status, name='application_status_update'),
    path('<int:pk>/', views.application_detail, name='application_detail'),
    path('<int:pk>update/', views.application_update, name='application_update'),
    path('<int:pk>delete/', views.application_delete, name='application_delete'),

    
]