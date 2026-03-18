# documents/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_documents, name='upload_documents'),
    path('search/', views.search, name='search'),
    path('all-documents/', views.all_documents, name='all_documents'),  # new page
]