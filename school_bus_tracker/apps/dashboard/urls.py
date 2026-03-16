# apps/dashboard/urls.py
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('dashboard/', views.school_dashboard, name='school_dashboard'),
    path('parent/', views.parent_dashboard, name='parent_dashboard'),
]
