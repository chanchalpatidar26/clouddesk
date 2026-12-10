from django.urls import path

from . import views

app_name = 'support'

urlpatterns = [
    path('', views.article_list, name='list'),
    path('new/', views.article_create, name='create'),
]