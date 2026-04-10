from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('book/', views.book_slot_view, name='book_slot'),
    path('register/', views.register_view, name='register'),
    path('history/', views.history_view, name='history'),
    path('download-pdf/', views.download_roster_pdf, name='download_pdf'),
    path('download-pdf/<str:date_str>/', views.download_roster_pdf, name='download_pdf_date'),
]
