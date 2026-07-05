from .models import Session


def site_settings(request):
    sessions = Session.objects.filter(statut='PUBLISHED').order_by('-annee')
    return {
        'site_name': 'MauriBac',
        'sessions_publiees': sessions,
        'current_year': 2026,
    }
