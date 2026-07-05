from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def mention_badge(mention):
    couleurs = {
        'TB': 'success',
        'B': 'info',
        'AB': 'primary',
        'P': 'warning',
        'AJ': 'danger',
        'NV': 'secondary',
    }
    labels = {
        'TB': 'Très Bien',
        'B': 'Bien',
        'AB': 'Assez Bien',
        'P': 'Passable',
        'AJ': 'Ajourné',
        'NV': 'Non Validé',
    }
    couleur = couleurs.get(mention, 'secondary')
    label = labels.get(mention, mention)
    return mark_safe(f'<span class="badge bg-{couleur}">{label}</span>')


@register.filter
def decision_badge(decision):
    couleurs = {
        'ADMIS': 'success',
        'AJOURNE': 'danger',
        'ABSENT': 'warning',
        'EXCLU': 'dark',
    }
    couleur = couleurs.get(decision, 'secondary')
    return mark_safe(f'<span class="badge bg-{couleur}">{decision}</span>')


@register.filter
def pourcentage(value, total):
    if total and total > 0:
        return round((value / total) * 100, 1)
    return 0


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, '')
