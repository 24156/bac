from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class Session(models.Model):
    TYPE_CHOICES = [
        ('BAC', 'Baccalauréat'),
        ('BREVET', 'Brevet'),
        ('CONCOURS', 'Concours'),
        ('AUTRE', 'Autre'),
    ]
    STATUS_CHOICES = [
        ('DRAFT', 'Brouillon'),
        ('PUBLISHED', 'Publié'),
    ]

    nom = models.CharField(max_length=255, verbose_name="Nom de la session")
    annee = models.IntegerField(
        verbose_name="Année",
        validators=[MinValueValidator(2000), MaxValueValidator(2030)]
    )
    type_examen = models.CharField(
        max_length=20, choices=TYPE_CHOICES, verbose_name="Type d'examen"
    )
    date_publication = models.DateTimeField(
        default=timezone.now, verbose_name="Date de publication"
    )
    statut = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='DRAFT',
        verbose_name="Statut"
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Session"
        verbose_name_plural = "Sessions"
        ordering = ['-annee', 'nom']
        unique_together = ['nom', 'annee']

    def __str__(self):
        return f"{self.nom} ({self.annee})"


class Candidat(models.Model):
    MENTION_CHOICES = [
        ('TB', 'Très Bien'),
        ('B', 'Bien'),
        ('AB', 'Assez Bien'),
        ('P', 'Passable'),
        ('AJ', 'Ajourné'),
        ('NV', 'Non Validé'),
    ]
    DECISION_CHOICES = [
        ('ADMIS', 'Admis'),
        ('AJOURNE', 'Ajourné'),
        ('ABSENT', 'Absent'),
        ('EXCLU', 'Exclu'),
    ]
    SEXE_CHOICES = [
        ('M', 'Masculin'),
        ('F', 'Féminin'),
    ]

    session = models.ForeignKey(
        Session, on_delete=models.CASCADE, related_name='candidats',
        verbose_name="Session"
    )
    numero_candidat = models.CharField(
        max_length=50, db_index=True, verbose_name="Numéro candidat"
    )
    nom = models.CharField(max_length=100, db_index=True, verbose_name="Nom")
    prenom = models.CharField(
        max_length=100, db_index=True, verbose_name="Prénom"
    )
    date_naissance = models.DateField(
        null=True, blank=True, verbose_name="Date de naissance"
    )
    lieu_naissance = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Lieu de naissance"
    )
    wilaya = models.CharField(
        max_length=100, db_index=True, null=True, blank=True,
        verbose_name="Wilaya"
    )
    moughataa = models.CharField(
        max_length=100, null=True, blank=True, verbose_name="Moughataa"
    )
    etablissement = models.CharField(
        max_length=255, db_index=True, null=True, blank=True,
        verbose_name="Établissement"
    )
    serie = models.CharField(
        max_length=100, db_index=True, null=True, blank=True,
        verbose_name="Série"
    )
    centre = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Centre"
    )
    moyenne = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True,
        verbose_name="Moyenne"
    )
    mention = models.CharField(
        max_length=5, choices=MENTION_CHOICES, null=True, blank=True,
        db_index=True, verbose_name="Mention"
    )
    decision = models.CharField(
        max_length=20, choices=DECISION_CHOICES, null=True, blank=True,
        db_index=True, verbose_name="Décision"
    )
    classement = models.IntegerField(
        null=True, blank=True, verbose_name="Classement"
    )
    sexe = models.CharField(
        max_length=1, choices=SEXE_CHOICES, null=True, blank=True,
        verbose_name="Sexe"
    )
    observations = models.TextField(
        null=True, blank=True, verbose_name="Observations"
    )
    photo = models.ImageField(
        upload_to='candidats/photos/', null=True, blank=True,
        verbose_name="Photo"
    )
    qr_code = models.ImageField(
        upload_to='candidats/qrcodes/', null=True, blank=True,
        verbose_name="QR Code"
    )
    slug = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    date_import = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Candidat"
        verbose_name_plural = "Candidats"
        ordering = ['session', 'classement', 'nom', 'prenom']
        indexes = [
            models.Index(fields=['session', 'numero_candidat']),
            models.Index(fields=['session', 'nom', 'prenom']),
            models.Index(fields=['wilaya', 'etablissement']),
        ]
        unique_together = ['session', 'numero_candidat']

    def __str__(self):
        return f"{self.nom} {self.prenom} - {self.numero_candidat}"


class ImportHistorique(models.Model):
    STATUS_CHOICES = [
        ('SUCCESS', 'Succès'),
        ('ERROR', 'Erreur'),
        ('PENDING', 'En attente'),
    ]

    session = models.ForeignKey(
        Session, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='imports', verbose_name="Session"
    )
    fichier = models.FileField(
        upload_to='imports/', verbose_name="Fichier importé",
        null=True, blank=True
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='PENDING',
        verbose_name="Statut"
    )
    total_lignes = models.IntegerField(
        default=0, verbose_name="Total lignes"
    )
    lignes_importees = models.IntegerField(
        default=0, verbose_name="Lignes importées"
    )
    lignes_erreur = models.IntegerField(
        default=0, verbose_name="Lignes en erreur"
    )
    message_erreur = models.TextField(
        null=True, blank=True, verbose_name="Message d'erreur"
    )
    importe_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Importé par"
    )
    date_import = models.DateTimeField(
        auto_now_add=True, verbose_name="Date d'import"
    )

    class Meta:
        verbose_name = "Historique d'import"
        verbose_name_plural = "Historiques d'import"
        ordering = ['-date_import']

    def __str__(self):
        return f"Import {self.session} - {self.date_import.strftime('%d/%m/%Y %H:%M')}"


class Sauvegarde(models.Model):
    nom = models.CharField(max_length=255, verbose_name="Nom de la sauvegarde")
    fichier = models.FileField(
        upload_to='sauvegardes/', verbose_name="Fichier"
    )
    taille = models.CharField(
        max_length=50, null=True, blank=True, verbose_name="Taille"
    )
    cree_par = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Sauvegarde"
        verbose_name_plural = "Sauvegardes"
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.nom} - {self.date_creation.strftime('%d/%m/%Y %H:%M')}"
