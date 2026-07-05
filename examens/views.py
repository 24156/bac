import os
import json
import uuid
import shutil
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.conf import settings
from django.db import connection
from django.core.files.storage import FileSystemStorage

from .models import Session, Candidat, ImportHistorique, Sauvegarde
from .forms import (
    SessionForm, ImportExcelForm, AdminUserForm, RechercheForm
)
from .utils import (
    importer_excel, exporter_excel, exporter_csv,
    PreviewImportData, detecter_colonnes, detecter_decision,
    detecter_mention, normalize_value, parse_date, parse_moyenne
)

# =============================================================================
# VUES PUBLIQUES
# =============================================================================


def home(request):
    sessions = Session.objects.filter(
        statut='PUBLISHED'
    ).annotate(
        nb_candidats=Count('candidats'),
        nb_admis=Count('candidats', filter=Q(candidats__decision='ADMIS'))
    ).order_by('-annee', 'nom')

    stats = {}
    if sessions.exists():
        total_candidats = sum(s.nb_candidats for s in sessions)
        total_admis = sum(s.nb_admis for s in sessions)
        stats = {
            'total_candidats': total_candidats,
            'total_admis': total_admis,
            'total_ajournes': total_candidats - total_admis,
            'taux_reussite': round(
                (total_admis / total_candidats * 100), 1
            ) if total_candidats > 0 else 0,
        }

    form = RechercheForm()
    form.fields['session'].queryset = sessions

    return render(request, 'examens/home.html', {
        'sessions': sessions,
        'stats': stats,
        'form': form,
    })


def resultats(request):
    form = RechercheForm(request.GET or None)
    queryset = Candidat.objects.select_related('session').all()

    if form.is_valid():
        q = form.cleaned_data.get('q')
        session = form.cleaned_data.get('session')
        wilaya = form.cleaned_data.get('wilaya')
        etablissement = form.cleaned_data.get('etablissement')
        serie = form.cleaned_data.get('serie')
        mention = form.cleaned_data.get('mention')
        decision = form.cleaned_data.get('decision')
        annee = form.cleaned_data.get('annee')

        if q:
            queryset = queryset.filter(
                Q(numero_candidat__icontains=q) |
                Q(nom__icontains=q) |
                Q(prenom__icontains=q)
            )
        if session:
            queryset = queryset.filter(session=session)
        if wilaya:
            queryset = queryset.filter(wilaya__icontains=wilaya)
        if etablissement:
            queryset = queryset.filter(etablissement__icontains=etablissement)
        if serie:
            queryset = queryset.filter(serie__icontains=serie)
        if mention:
            queryset = queryset.filter(mention=mention)
        if decision:
            queryset = queryset.filter(decision=decision)
        if annee:
            queryset = queryset.filter(session__annee=annee)

    paginator = Paginator(queryset, 50)
    page = request.GET.get('page', 1)

    try:
        candidats = paginator.page(page)
    except (PageNotAnInteger, EmptyPage):
        candidats = paginator.page(1)

    wilayas = Candidat.objects.exclude(
        wilaya__isnull=True
    ).exclude(
        wilaya__exact=''
    ).values_list('wilaya', flat=True).distinct().order_by('wilaya')

    series = Candidat.objects.exclude(
        serie__isnull=True
    ).exclude(
        serie__exact=''
    ).values_list('serie', flat=True).distinct().order_by('serie')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        html = render_to_string('examens/partials/resultats_liste.html', {
            'candidats': candidats,
        })
        return JsonResponse({
            'html': html,
            'page': candidats.number,
            'total_pages': candidats.paginator.num_pages,
            'total': candidats.paginator.count,
            'has_next': candidats.has_next(),
            'has_prev': candidats.has_previous(),
        })

    return render(request, 'examens/resultats.html', {
        'candidats': candidats,
        'form': form,
        'wilayas': wilayas,
        'series': series,
    })


def resultat_detail(request, slug):
    candidat = get_object_or_404(
        Candidat.objects.select_related('session'), slug=slug
    )
    return render(request, 'examens/resultat_detail.html', {
        'candidat': candidat,
    })


def statistiques(request):
    session_id = request.GET.get('session')
    base_qs = Candidat.objects.select_related('session').all()

    if session_id:
        base_qs = base_qs.filter(session_id=session_id)

    total = base_qs.count()
    admis = base_qs.filter(decision='ADMIS').count()
    ajournes = base_qs.filter(decision='AJOURNE').count()
    taux = round((admis / total * 100), 1) if total > 0 else 0

    wilaya_stats = list(
        base_qs.exclude(wilaya__isnull=True).exclude(wilaya__exact='')
        .values('wilaya')
        .annotate(total=Count('id'), admis=Count('id', filter=Q(decision='ADMIS')))
        .order_by('-total')[:20]
    )

    serie_stats = list(
        base_qs.exclude(serie__isnull=True).exclude(serie__exact='')
        .values('serie')
        .annotate(total=Count('id'), admis=Count('id', filter=Q(decision='ADMIS')))
        .order_by('-total')
    )

    mention_stats = list(
        base_qs.exclude(mention__isnull=True).exclude(mention__exact='')
        .values('mention')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    top_etablissements = list(
        base_qs.exclude(etablissement__isnull=True).exclude(etablissement__exact='')
        .values('etablissement')
        .annotate(total=Count('id'), admis=Count('id', filter=Q(decision='ADMIS')))
        .order_by('-admis')[:10]
    )

    decision_stats = list(
        base_qs.values('decision')
        .annotate(total=Count('id'))
        .order_by('-total')
    )

    sessions = Session.objects.filter(statut='PUBLISHED').order_by('-annee')

    context = {
        'total': total,
        'admis': admis,
        'ajournes': ajournes,
        'taux': taux,
        'wilaya_stats': json.dumps(wilaya_stats),
        'serie_stats': json.dumps(serie_stats),
        'mention_stats': json.dumps(mention_stats),
        'top_etablissements': json.dumps(top_etablissements),
        'decision_stats': json.dumps(decision_stats),
        'sessions': sessions,
        'session_id': session_id,
    }
    return render(request, 'examens/statistiques.html', context)


# =============================================================================
# EXPORT
# =============================================================================


def exporter(request, format):
    queryset = Candidat.objects.select_related('session').all()

    session_id = request.GET.get('session')
    if session_id:
        queryset = queryset.filter(session_id=session_id)

    decision = request.GET.get('decision')
    if decision:
        queryset = queryset.filter(decision=decision)

    q = request.GET.get('q')
    if q:
        queryset = queryset.filter(
            Q(numero_candidat__icontains=q) |
            Q(nom__icontains=q) |
            Q(prenom__icontains=q)
        )

    filename = f"resultats_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    if format == 'excel':
        return exporter_excel(queryset, f"{filename}.xlsx")
    elif format == 'csv':
        return exporter_csv(queryset, f"{filename}.csv")

    return redirect('examens:resultats')


# =============================================================================
# VUES ADMIN
# =============================================================================


def admin_login(request):
    if request.user.is_authenticated:
        return redirect('examens_admin:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            messages.success(request, "Connexion réussie")
            return redirect('examens_admin:dashboard')
        else:
            messages.error(
                request, "Identifiants incorrects ou compte non autorisé"
            )

    return render(request, 'examens/admin/login.html')


def admin_logout_view(request):
    logout(request)
    return redirect('examens:home')


@login_required
def admin_dashboard(request):
    total_sessions = Session.objects.count()
    total_candidats = Candidat.objects.count()
    total_admis = Candidat.objects.filter(decision='ADMIS').count()
    total_imports = ImportHistorique.objects.count()

    sessions = Session.objects.annotate(
        nb_candidats=Count('candidats')
    ).order_by('-annee', 'nom')[:10]

    imports_recents = ImportHistorique.objects.select_related(
        'session', 'importe_par'
    ).order_by('-date_import')[:10]

    context = {
        'total_sessions': total_sessions,
        'total_candidats': total_candidats,
        'total_admis': total_admis,
        'total_imports': total_imports,
        'sessions': sessions,
        'imports_recents': imports_recents,
    }
    return render(request, 'examens/admin/dashboard.html', context)


# Sessions
@login_required
def admin_sessions(request):
    sessions = Session.objects.annotate(
        nb_candidats=Count('candidats')
    ).order_by('-annee', 'nom')

    return render(request, 'examens/admin/sessions.html', {
        'sessions': sessions,
    })


@login_required
def admin_session_create(request):
    if request.method == 'POST':
        form = SessionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Session créée avec succès")
            return redirect('examens_admin:sessions')
    else:
        form = SessionForm()
    return render(request, 'examens/admin/session_form.html', {
        'form': form, 'titre': 'Nouvelle session'
    })


@login_required
def admin_session_edit(request, pk):
    session = get_object_or_404(Session, pk=pk)
    if request.method == 'POST':
        form = SessionForm(request.POST, instance=session)
        if form.is_valid():
            form.save()
            messages.success(request, "Session modifiée avec succès")
            return redirect('examens_admin:sessions')
    else:
        form = SessionForm(instance=session)
    return render(request, 'examens/admin/session_form.html', {
        'form': form, 'titre': 'Modifier la session', 'session': session
    })


@login_required
def admin_session_delete(request, pk):
    session = get_object_or_404(Session, pk=pk)
    if request.method == 'POST':
        nb_candidats = session.candidats.count()
        session.delete()
        messages.success(
            request,
            f"Session supprimée avec {nb_candidats} candidats"
        )
        return redirect('examens_admin:sessions')
    return render(request, 'examens/admin/session_confirm_delete.html', {
        'session': session
    })


# Import
@login_required
def admin_import(request):
    action = request.POST.get('action', '')

    if request.method == 'POST' and action == 'preview':
        form = ImportExcelForm(request.POST, request.FILES)
        if form.is_valid():
            session = form.cleaned_data['session']
            fichier = request.FILES['fichier']

            tmp_dir = os.path.join(settings.MEDIA_ROOT, 'tmp')
            os.makedirs(tmp_dir, exist_ok=True)
            ext = os.path.splitext(fichier.name)[1] or '.xlsx'
            tmp_name = f"import_{uuid.uuid4().hex}{ext}"
            tmp_path = os.path.join(tmp_dir, tmp_name)
            with open(tmp_path, 'wb+') as dest:
                for chunk in fichier.chunks():
                    dest.write(chunk)

            request.session['import_tmp_file'] = tmp_path
            request.session['import_session_id'] = session.id
            request.session['import_filename'] = fichier.name

            return redirect('examens_admin:preview_import')
        else:
            return render(request, 'examens/admin/import.html', {'form': form})

    if request.method == 'POST' and action == 'confirm':
        tmp_path = request.session.get('import_tmp_file')
        session_id = request.session.get('import_session_id')
        filename = request.session.get('import_filename', 'fichier.xlsx')

        if not tmp_path or not os.path.exists(tmp_path):
            messages.error(request, "Fichier temporaire introuvable. Veuillez recommencer.")
            return redirect('examens_admin:import')

        if not session_id:
            messages.error(request, "Session invalide. Veuillez recommencer.")
            return redirect('examens_admin:import')

        try:
            with open(tmp_path, 'rb') as f:
                from django.core.files.base import ContentFile
                fichier_content = ContentFile(f.read(), name=filename)

            result = importer_excel(session_id, fichier_content, request.user)

            if result.get('success'):
                messages.success(
                    request,
                    f"Import réussi : {result['importes']} candidats importés "
                    f"sur {result['total']} lignes traitées."
                )
            else:
                msg = f"Import terminé : {result['importes']} importés, {result['erreurs']} erreurs. "
                msg += ' '.join(result['messages'])
                messages.warning(request, msg)
        except Exception as e:
            logger.error(f"Erreur confirmation import: {e}", exc_info=True)
            messages.error(request, f"Erreur lors de l'import : {str(e)}")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            for key in ['import_tmp_file', 'import_session_id', 'import_filename']:
                request.session.pop(key, None)

        return redirect('examens_admin:import_history')

    form = ImportExcelForm()
    return render(request, 'examens/admin/import.html', {'form': form})


@login_required
def admin_preview_import(request):
    tmp_path = request.session.get('import_tmp_file')
    session_id = request.session.get('import_session_id')

    if not tmp_path or not os.path.exists(tmp_path):
        messages.error(request, "Aucun fichier à prévisualiser. Veuillez d'abord sélectionner un fichier.")
        return redirect('examens_admin:import')

    session = get_object_or_404(Session, pk=session_id)
    preview = PreviewImportData(session_id, tmp_path)

    if hasattr(preview, 'erreur'):
        messages.error(request, f"Erreur lors de la lecture du fichier : {preview.erreur}")
        return redirect('examens_admin:import')

    if not preview.entetes:
        messages.error(request, "Impossible de détecter les en-têtes du fichier. Vérifiez que le fichier contient une ligne d'en-tête avec des noms de colonnes.")
        return redirect('examens_admin:import')

    from examens.utils import COLONNES_MAPPING
    colonnes_reconnues = {
        k: v for k, v in preview.colonnes.items()
        if v in COLONNES_MAPPING
    }
    colonnes_non_reconnues = [
        e for e, v in preview.colonnes.items()
        if v not in COLONNES_MAPPING
    ]

    return render(request, 'examens/admin/preview_import.html', {
        'session': session,
        'session_id': session_id,
        'entetes': preview.entetes,
        'colonnes': preview.colonnes,
        'data': preview.data[:100],
        'total_lignes': len(preview.raw_data) if preview.raw_data else 0,
        'total_colonnes': len(preview.entetes),
        'colonnes_reconnues': colonnes_reconnues,
        'colonnes_non_reconnues': colonnes_non_reconnues,
        'stats': preview.stats if hasattr(preview, 'stats') else None,
    })


@login_required
def admin_import_history(request):
    imports = ImportHistorique.objects.select_related(
        'session', 'importe_par'
    ).all().order_by('-date_import')

    paginator = Paginator(imports, 20)
    page = request.GET.get('page', 1)

    try:
        imports_page = paginator.page(page)
    except (PageNotAnInteger, EmptyPage):
        imports_page = paginator.page(1)

    return render(request, 'examens/admin/imports_history.html', {
        'imports': imports_page,
    })


# Administrateurs
@login_required
def admin_list(request):
    if not request.user.is_superuser:
        messages.error(request, "Accès réservé aux superutilisateurs")
        return redirect('examens_admin:dashboard')

    admins = User.objects.filter(is_staff=True).order_by('username')
    return render(request, 'examens/admin/admin_list.html', {
        'admins': admins,
    })


@login_required
def admin_create(request):
    if not request.user.is_superuser:
        messages.error(request, "Accès réservé aux superutilisateurs")
        return redirect('examens_admin:dashboard')

    if request.method == 'POST':
        form = AdminUserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_staff = True
            user.save()
            messages.success(request, f"Administrateur {user.username} créé")
            return redirect('examens_admin:admin_list')
    else:
        form = AdminUserForm()
    return render(request, 'examens/admin/admin_form.html', {
        'form': form, 'titre': 'Nouvel administrateur'
    })


@login_required
def admin_toggle_active(request, pk):
    if not request.user.is_superuser:
        return JsonResponse({'error': 'Permission refusée'}, status=403)

    user = get_object_or_404(User, pk=pk)
    if user != request.user:
        user.is_active = not user.is_active
        user.save()
        return JsonResponse({'active': user.is_active})
    return JsonResponse({'error': 'Vous ne pouvez pas vous désactiver'}, status=400)


# Sauvegarde
@login_required
def admin_backup(request):
    if request.method == 'POST':
        try:
            db_path = settings.DATABASES['default']['NAME']
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"sauvegarde_{timestamp}.sqlite3"
            backup_dir = os.path.join(settings.MEDIA_ROOT, 'sauvegardes')
            os.makedirs(backup_dir, exist_ok=True)
            backup_path = os.path.join(backup_dir, backup_name)

            shutil.copy2(db_path, backup_path)
            taille = os.path.getsize(backup_path)
            taille_str = (
                f"{taille / 1024 / 1024:.1f} Mo"
                if taille > 1024 * 1024
                else f"{taille / 1024:.1f} Ko"
            )

            Sauvegarde.objects.create(
                nom=backup_name,
                fichier=f"sauvegardes/{backup_name}",
                taille=taille_str,
                cree_par=request.user,
            )
            messages.success(request, f"Sauvegarde créée : {backup_name}")
        except Exception as e:
            messages.error(request, f"Erreur lors de la sauvegarde : {e}")

        return redirect('examens_admin:backup')

    sauvegardes = Sauvegarde.objects.all().order_by('-date_creation')[:20]
    return render(request, 'examens/admin/backup.html', {
        'sauvegardes': sauvegardes,
    })
