from django.urls import path

from . import views

app_name = 'tickets'

urlpatterns = [
    path('', views.ticket_list, name='list'),
    path('new/', views.ticket_create, name='create'),
    path('notifications/', views.notification_list, name='notifications'),
    path('notifications/<int:pk>/open/', views.notification_open, name='notification_open'),
    path('<int:pk>/', views.ticket_detail, name='detail'),
]