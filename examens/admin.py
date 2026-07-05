from django.contrib import admin
from django.utils.html import format_html
from .models import Session, Candidat, ImportHistorique, Sauvegarde


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ['nom', 'annee', 'type_examen', 'statut', 'date_publication', 'nb_candidats']
    list_filter = ['type_examen', 'statut', 'annee']
    search_fields = ['nom', 'type_examen']
    prepopulated_fields = {}

    def nb_candidats(self, obj):
        return obj.candidats.count()
    nb_candidats.short_description = "Candidats"


@admin.register(Candidat)
class CandidatAdmin(admin.ModelAdmin):
    list_display = ['numero_candidat', 'nom', 'prenom', 'session', 'moyenne', 'mention', 'decision']
    list_filter = ['session', 'mention', 'decision', 'wilaya', 'serie']
    search_fields = ['numero_candidat', 'nom', 'prenom']
    list_select_related = ['session']
    date_hierarchy = 'session__date_publication'


@admin.register(ImportHistorique)
class ImportHistoriqueAdmin(admin.ModelAdmin):
    list_display = ['session', 'status', 'total_lignes', 'lignes_importees', 'lignes_erreur', 'date_import', 'afficher_message']
    list_filter = ['status', 'session']
    readonly_fields = ['date_import', 'message_erreur']

    def afficher_message(self, obj):
        if obj.message_erreur:
            return format_html(
                '<span title="{}"><i class="bi bi-info-circle"></i> Détails</span>',
                obj.message_erreur
            )
        return '-'
    afficher_message.short_description = "Message"


@admin.register(Sauvegarde)
class SauvegardeAdmin(admin.ModelAdmin):
    list_display = ['nom', 'taille', 'date_creation']
    readonly_fields = ['date_creation']
