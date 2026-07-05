from django.urls import path
from . import views

app_name = 'examens_admin'

urlpatterns = [
    path('login/', views.admin_login, name='login'),
    path('logout/', views.admin_logout_view, name='logout'),
    path('dashboard/', views.admin_dashboard, name='dashboard'),

    path('sessions/', views.admin_sessions, name='sessions'),
    path('sessions/create/', views.admin_session_create, name='session_create'),
    path('sessions/<int:pk>/edit/', views.admin_session_edit, name='session_edit'),
    path('sessions/<int:pk>/delete/', views.admin_session_delete, name='session_delete'),

    path('import/', views.admin_import, name='import'),
    path('import/preview/', views.admin_preview_import, name='preview_import'),
    path('import/history/', views.admin_import_history, name='import_history'),

    path('admins/', views.admin_list, name='admin_list'),
    path('admins/create/', views.admin_create, name='admin_create'),
    path('admins/<int:pk>/toggle/', views.admin_toggle_active, name='admin_toggle_active'),

    path('backup/', views.admin_backup, name='backup'),
]
