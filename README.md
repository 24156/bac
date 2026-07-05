# MauriBac - Plateforme de Résultats d'Examens Nationaux

Plateforme web moderne pour la publication et la consultation des résultats des examens nationaux mauritaniens (Baccalauréat, Brevet, Concours).

## Fonctionnalités

### Côté Public
- Consultation des résultats par numéro candidat, nom ou prénom
- Recherche avancée avec filtres (wilaya, établissement, série, session, mention, décision)
- Affichage détaillé des résultats avec photo et QR Code
- Impression et export PDF
- Statistiques interactives avec graphiques Chart.js
- Mode clair/sombre
- Design responsive (mobile, tablette, desktop)

### Côté Administrateur
- Tableau de bord complet
- Gestion des sessions d'examens
- Import Excel (.xlsx) avec détection automatique des colonnes
- Prévisualisation avant import
- Historique des imports
- Gestion des administrateurs
- Sauvegarde de la base de données

## Technologies

- **Backend:** Django 4.2
- **Frontend:** Bootstrap 5.3, HTML5, CSS3, JavaScript
- **Base de données:** SQLite (développement)
- **Graphiques:** Chart.js 4.4
- **Import:** openpyxl
- **QR Codes:** qrcode + Pillow

## Installation rapide

```bash
# 1. Cloner le projet
git clone <url-du-repo>
cd mauribac

# 2. Créer l'environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Migrations
python manage.py makemigrations
python manage.py migrate

# 5. Créer le superutilisateur
python manage.py createsuperuser

# 6. Lancer le serveur
python manage.py runserver
```

## Utilisation

1. Connectez-vous à `/admin/login/` avec vos identifiants
2. Créez une session d'examen (Bac 2026, Brevet 2026, etc.)
3. Importez un fichier Excel via le menu "Import Excel"
4. Les résultats sont immédiatement consultables sur la page d'accueil

## Structure du fichier Excel

Le système détecte automatiquement les colonnes. Format reconnu :

| Colonne | Description | Obligatoire |
|---------|-------------|-------------|
| Numéro candidat | Identifiant unique | Oui |
| Nom | Nom de famille | Oui |
| Prénom | Prénom(s) | Oui |
| Date de naissance | Format flexible | Non |
| Wilaya | Wilaya d'origine | Non |
| Moughataa | Moughataa | Non |
| Établissement | Lycée/École | Non |
| Série | Filière (Sciences, Lettres...) | Non |
| Centre | Centre d'examen | Non |
| Moyenne | Note sur 20 | Non |
| Mention | TB, B, AB, P, AJ | Non |
| Décision | Admis/Ajourné | Non |
| Classement | Rang | Non |
| Observations | Remarques | Non |

Si les colonnes Mention/Décision sont absentes, le système les déduit automatiquement de la moyenne.

## Sécurité

- Protection CSRF
- Validation des fichiers Excel
- Authentification sécurisée
- Gestion des sessions
- Logs d'erreurs

## Performances

- Pagination serveur
- Indexation SQL optimisée
- Requêtes AJAX pour la recherche
- Cache des templates
- Gestion de 500 000+ candidats

## Structure du projet

```
mauribac/
├── manage.py
├── requirements.txt
├── README.md
├── mauribac/           # Configuration Django
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── examens/            # Application principale
│   ├── models.py       # Modèles (Session, Candidat, ImportHistorique)
│   ├── views.py        # Vues (publiques + admin)
│   ├── forms.py        # Formulaires
│   ├── utils.py        # Import Excel, export, QR Code
│   ├── admin.py        # Interface d'admin Django
│   ├── urls.py         # Routes
│   ├── templates/      # Templates HTML
│   ├── static/         # CSS, JavaScript
│   └── templatetags/   # Filtres personnalisés
└── media/              # Fichiers uploadés
```

## Licence

Ministère de l'Éducation Nationale de Mauritanie
# bac
