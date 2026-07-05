from django.urls import path
from . import views

app_name = 'examens'

urlpatterns = [
    path('', views.home, name='home'),
    path('resultats/', views.resultats, name='resultats'),
    path('resultat/<uuid:slug>/', views.resultat_detail, name='resultat_detail'),
    path('statistiques/', views.statistiques, name='statistiques'),
    path('exporter/<str:format>/', views.exporter, name='exporter'),
]
