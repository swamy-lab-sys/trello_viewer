"""
URL configuration for board app.
"""
from django.urls import path
from . import views

app_name = 'board'

urlpatterns = [
    path('', views.ticket_list, name='ticket_list'),
    path('tickets/', views.ticket_list, name='tickets'),
    path('ticket/<int:ticket_id>/', views.ticket_detail, name='ticket_detail'),
    path('upload/', views.upload_json, name='upload'),
]
