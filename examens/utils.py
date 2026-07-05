import io
import csv
import json
import re
import unicodedata
import qrcode
import logging
from datetime import datetime, date
from decimal import Decimal

from django.db import transaction
from django.conf import settings
from django.core.files.base import ContentFile
from django.http import HttpResponse
from django.template.loader import get_template

import openpyxl

from .models import Candidat, ImportHistorique

logger = logging.getLogger(__name__)

COLONNES_MAPPING = {
    'numero_candidat': [
        'numero candidat', 'numéro candidat', 'n candidat', 'n° candidat',
        'numero', 'numéro', 'n°', 'num candidat', 'numcandidat',
        'matricule', 'n_candidat', 'n candidat', 'no candidat',
        'num_candidat', 'identifiant', 'id candidat',
        'numero inscription', "n° inscription", 'numero table',
        'nodoss', 'n dossier', 'n° dossier', 'numero dossier', 'num dossier',
        'dossier',
    ],
    'nom': [
        'nom', 'name', 'nom famille', 'nom de famille', 'nom_famille',
        'nomdefamille', 'lastname', 'family name', 'nom complet',
        'nom et prenom',
        'nom_fr', 'nom_ar', 'nom fr', 'nom ar',
    ],
    'prenom': [
        'prenom', 'prénom', 'prenoms', 'prénoms', 'firstname',
        'given name', 'given_name', 'prenom(s)', 'prénom(s)',
    ],
    'date_naissance': [
        'date naissance', 'date de naissance', 'date_naissance',
        'date naiss', 'birth date', 'birthdate', 'birth_date',
        'ddn', 'ne le', 'né le', 'nee le', 'née le',
        'datenaissance', 'date nais', 'd naissance',
        'naissance', 'datn', 'date n',
    ],
    'lieu_naissance': [
        'lieu naissance', 'lieu de naissance', 'lieu_naissance',
        'lieu naiss', 'birth place', 'birthplace', 'place of birth',
        'ville naissance', 'village naissance',
        'lieunaissance', 'lieu nais',
        'lieun_fr', 'lieun_ar', 'lieun fr', 'lieun ar',
        'lieunn_ar', 'lieunn ar', 'lieun',
    ],
    'wilaya': [
        'wilaya', 'wilayas', 'region', 'région',
        'wilaya_fr', 'wilaya_ar', 'wilaya fr', 'wilaya ar',
    ],
    'moughataa': [
        'moughataa', 'moughataas', 'departement', 'département',
        'moughataa',
    ],
    'etablissement': [
        'etablissement', 'établissement', 'ecole', 'école',
        'lycee', 'lycée', 'institution', 'etab',
        'nom etablissement', 'nom établissement',
        'etablissement frequentation', 'etablisement',
        'etablissement_fr', 'etablissement_ar',
        'etablissement fr', 'etablissement ar',
    ],
    'serie': [
        'serie', 'série', 'filiere', 'filière', 'section',
        'serie bac', 'série bac',
    ],
    'centre': [
        'centre', 'center', 'centre examen', 'centre d examen',
        'centre_examen', 'centre ex', 'centre exam',
        'centre examen_fr', 'centre examen_ar',
        'centre examen fr', 'centre examen ar',
    ],
    'moyenne': [
        'moyenne', 'average', 'note', 'moy',
        'moyenne generale', 'moyenne générale', 'moy gen',
        'note finale', 'total', 'note total',
        'point', 'points',
        'moy bac', 'moyenne bac',
    ],
    'mention': [
        'mention', 'grade',
    ],
    'decision': [
        'decision', 'décision', 'resultat', 'résultat',
        'statut', 'status', 'admis', 'admission',
    ],
    'classement': [
        'classement', 'rang', 'rank', 'position', 'place',
    ],
    'observations': [
        'observations', 'observation', 'remarques', 'notes',
        'commentaire', 'commentaires',
    ],
    'sexe': [
        'sexe', 'sex', 'genre', 'gender',
    ],
}


def normaliser_texte(texte):
    texte = texte.strip().lower()
    texte = unicodedata.normalize('NFKD', texte)
    texte = texte.encode('ascii', 'ignore').decode('ascii')
    texte = re.sub(r'[_\-\s]+', ' ', texte)
    texte = texte.strip()
    return texte


def bigram_similarite(s1, s2):
    bigrams1 = set(s1[i:i+2] for i in range(len(s1)-1))
    bigrams2 = set(s2[i:i+2] for i in range(len(s2)-1))
    if not bigrams1 or not bigrams2:
        return 0.0
    intersection = bigrams1 & bigrams2
    return 2.0 * len(intersection) / (len(bigrams1) + len(bigrams2))


def detecter_colonnes(entetes):
    SEUIL_WORD = 0.5
    SEUIL_BIGRAM = 0.6

    mapping = {}
    for entete in entetes:
        entete_normalisee = normaliser_texte(entete)
        meilleur_score = 0
        meilleur_champ = None

        for champ, alias_list in COLONNES_MAPPING.items():
            for alias in alias_list:
                alias_normalise = normaliser_texte(alias)

                mots_entete = set(entete_normalisee.split())
                mots_alias = set(alias_normalise.split())
                communs = mots_entete & mots_alias

                score = 0.0

                if communs:
                    score = len(communs) / max(len(mots_entete), len(mots_alias))
                    if entete_normalisee == alias_normalise:
                        score = 1.0
                    elif communs == mots_entete and len(communs) >= 1:
                        score = max(score, 0.8)
                    elif communs == mots_alias and len(communs) >= 1:
                        score = max(score, 0.8)

                if score < SEUIL_WORD:
                    bigram_score = bigram_similarite(entete_normalisee, alias_normalise)
                    if bigram_score > score and bigram_score >= SEUIL_BIGRAM:
                        score = bigram_score

                if score > meilleur_score:
                    meilleur_score = score
                    meilleur_champ = champ

        if meilleur_champ and meilleur_score >= SEUIL_WORD:
            mapping[entete] = meilleur_champ
        else:
            mapping[entete] = entete

    return mapping


def normalize_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = value.strip()
        if value == '' or value == '-' or value == 'N/A':
            return None
        return value
    return value


FR_MONTHS = {
    'janvier': '01', 'février': '02', 'mars': '03', 'avril': '04',
    'mai': '05', 'juin': '06', 'juillet': '07', 'août': '08',
    'septembre': '09', 'octobre': '10', 'novembre': '11', 'décembre': '12',
}

def parse_date(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        value = value.strip()
        v = value.lower()
        for fr, num in FR_MONTHS.items():
            if fr in v:
                v = v.replace(fr, num)
                break
        v = re.sub(r'\s+', ' ', v)
        formats = ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%Y/%m/%d',
                   '%d.%m.%Y', '%d %m %Y', '%d %m %Y %H:%M',
                   '%d %m %Y %H:%M:%S',
                   '%d/%m/%Y %H:%M:%S', '%Y-%m-%d %H:%M:%S',
                   '%Y-%m-%dT%H:%M:%S',
                   '%d/%m/%Y %H:%M', '%Y-%m-%d %H:%M']
        for fmt in formats:
            try:
                return datetime.strptime(v, fmt).date()
            except ValueError:
                continue
    return None


def parse_moyenne(value):
    if not value:
        return None
    try:
        return Decimal(str(value).replace(',', '.'))
    except (ValueError, TypeError, DecimalException):
        return None


def detecter_decision(moyenne, decision_raw):
    if decision_raw:
        decision_raw = decision_raw.strip().upper()
        if 'ADMIS' in decision_raw or 'REÇU' in decision_raw or 'RECU' in decision_raw:
            return 'ADMIS'
        if 'AJOURN' in decision_raw or 'ECHOUE' in decision_raw or 'ECHEC' in decision_raw:
            return 'AJOURNE'
        if 'ABSENT' in decision_raw:
            return 'ABSENT'
        if 'EXCLU' in decision_raw:
            return 'EXCLU'
    if moyenne is not None:
        try:
            m = float(moyenne)
            if m >= 10:
                return 'ADMIS'
            else:
                return 'AJOURNE'
        except (ValueError, TypeError):
            pass
    return 'AJOURNE'


def detecter_mention(moyenne):
    if moyenne is None:
        return 'NV'
    try:
        m = float(moyenne)
        if m >= 16:
            return 'TB'
        elif m >= 14:
            return 'B'
        elif m >= 12:
            return 'AB'
        elif m >= 10:
            return 'P'
        else:
            return 'AJ'
    except (ValueError, TypeError):
        return 'NV'


def generer_qr_code(candidat):
    try:
        url = f"{settings.SITE_URL or 'http://localhost:8000'}/resultat/{candidat.slug}/"
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        return ContentFile(buffer.getvalue(), name=f'qr_{candidat.slug}.png')
    except Exception as e:
        logger.error(f"Erreur génération QR code: {e}")
        return None


def trouver_sheet_avec_donnees(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True, max_row=5):
            for cell in row:
                if cell is not None and str(cell).strip():
                    return ws
    return wb.active


def importer_excel(session_id, fichier, utilisateur):
    result = {
        'success': True,
        'total': 0,
        'importes': 0,
        'erreurs': 0,
        'messages': [],
        'detail_erreurs': [],
    }

    try:
        wb = openpyxl.load_workbook(fichier, read_only=True, data_only=True)
        ws = trouver_sheet_avec_donnees(wb)

        lignes_brutes = list(ws.iter_rows(values_only=True))
        if not lignes_brutes:
            result['success'] = False
            result['messages'].append('Le fichier est vide')
            return result

        ligne_entete = None
        start_idx = 0
        mots_cles = ['candidat', 'nom', 'prenom', 'numero', 'moyenne', 'note', 'wilaya', 'serie', 'decision', 'naissance', 'lieu', 'etablissement', 'centre', 'dossier', 'nodoss', 'datn']
        for i, row in enumerate(lignes_brutes):
            cellules = [str(c).strip() if c else '' for c in row]
            cellules_non_vides = [c for c in cellules if c]
            if any(any(mot in c.lower() for mot in mots_cles) for c in cellules_non_vides):
                ligne_entete = cellules
                start_idx = i + 1
                break

        if not ligne_entete:
            ligne_entete = [str(c).strip() if c else '' for c in lignes_brutes[0]]
            start_idx = 1

        entetes = ligne_entete
        colonnes = detecter_colonnes(entetes)
        lignes = lignes_brutes[start_idx:]

        lignes = [row for row in lignes if any(c is not None for c in row)]

        result['total'] = len(lignes)

        champs_attendus = ['numero_candidat', 'nom']

        champs_trouves = set()
        colonnes_trouvees_list = []
        for k, v in colonnes.items():
            if v in COLONNES_MAPPING:
                champs_trouves.add(v)
                colonnes_trouvees_list.append(f"{k}→{v}")

        champs_manquants = []
        for champ in champs_attendus:
            if champ not in champs_trouves:
                champs_manquants.append(champ)

        if champs_manquants:
            result['success'] = False
            msg = f"Colonnes obligatoires manquantes : {', '.join(champs_manquants)}. "
            msg += f"Colonnes détectées : {', '.join(colonnes_trouvees_list) if colonnes_trouvees_list else 'aucune'}. "
            msg += "Vérifiez que les en-têtes du fichier correspondent aux noms attendus (Numéro candidat, Nom, Prénom, ...)."
            result['messages'].append(msg)
            return result

        index_map = {}
        for i, entete in enumerate(entetes):
            champ = colonnes.get(entete)
            if champ in COLONNES_MAPPING and champ not in index_map:
                index_map[champ] = i

        champs_non_mappes = [e for e in entetes if e in colonnes and colonnes[e] not in COLONNES_MAPPING]
        if champs_non_mappes:
            result['messages'].append(
                f"Colonnes non reconnues : {', '.join(champs_non_mappes)}"
            )

        candidats_a_creer = []
        erreurs_lignes = 0
        details_erreurs = []

        for idx, row in enumerate(lignes, start=start_idx + 1):
            try:
                row_data = {}
                for champ, col_idx in index_map.items():
                    val = normalize_value(row[col_idx] if col_idx < len(row) else None)
                    row_data[champ] = val

                if not row_data.get('numero_candidat'):
                    continue

                date_naiss = parse_date(row_data.get('date_naissance'))
                moyenne = parse_moyenne(row_data.get('moyenne'))
                decision = row_data.get('decision', '')
                if not decision and moyenne is not None:
                    decision = detecter_decision(moyenne, None)
                elif decision:
                    decision = detecter_decision(moyenne, decision)

                mention = row_data.get('mention', '')
                if not mention and moyenne is not None:
                    mention = detecter_mention(moyenne)

                candidat = Candidat(
                    session_id=session_id,
                    numero_candidat=str(row_data.get('numero_candidat', '')),
                    nom=str(row_data.get('nom', '')),
                    prenom=str(row_data.get('prenom', '')),
                    date_naissance=date_naiss,
                    lieu_naissance=row_data.get('lieu_naissance'),
                    wilaya=row_data.get('wilaya'),
                    moughataa=row_data.get('moughataa'),
                    etablissement=row_data.get('etablissement'),
                    serie=row_data.get('serie'),
                    centre=row_data.get('centre'),
                    moyenne=moyenne,
                    mention=mention,
                    decision=decision,
                    classement=row_data.get('classement'),
                    sexe=row_data.get('sexe'),
                    observations=row_data.get('observations'),
                )
                candidats_a_creer.append(candidat)
            except Exception as e:
                erreurs_lignes += 1
                msg_err = f"Ligne {idx}: {e}"
                details_erreurs.append(msg_err)
                logger.error(msg_err)
                continue

        if candidats_a_creer:
            with transaction.atomic():
                Candidat.objects.bulk_create(
                    candidats_a_creer,
                    ignore_conflicts=True,
                    batch_size=1000
                )

            total_candidats = len(candidats_a_creer)
            if total_candidats <= 2000:
                numeros = [c.numero_candidat for c in candidats_a_creer]
                qr_batch_size = 300
                for i in range(0, len(numeros), qr_batch_size):
                    batch_nums = numeros[i:i + qr_batch_size]
                    batch_candidats = list(Candidat.objects.filter(
                        session_id=session_id,
                        numero_candidat__in=batch_nums
                    ))
                    for candidat in batch_candidats:
                        try:
                            qr_img = generer_qr_code(candidat)
                            if qr_img:
                                candidat.qr_code.save(
                                    f'qr_{candidat.slug}.png', qr_img, save=False
                                )
                        except Exception as e:
                            logger.error(
                                f"Erreur QR code pour {candidat.numero_candidat}: {e}"
                            )
                    Candidat.objects.bulk_update(batch_candidats, ['qr_code'])

        nb_doublons = result['total'] - len(candidats_a_creer) - erreurs_lignes
        result['importes'] = len(candidats_a_creer)
        result['erreurs'] = erreurs_lignes
        result['detail_erreurs'] = details_erreurs

        if erreurs_lignes > 0 and len(candidats_a_creer) == 0:
            result['success'] = False
        else:
            result['success'] = True

        lignes_ignorees = result['total'] - result['importes'] - result['erreurs']
        msg_parts = []
        if result['importes'] > 0:
            msg_parts.append(f"{result['importes']} candidats importés")
        if result['erreurs'] > 0:
            msg_parts.append(f"{result['erreurs']} lignes en erreur")
        if lignes_ignorees > 0:
            msg_parts.append(f"{lignes_ignorees} lignes ignorées (vides ou doublons)")
        result['messages'].append('Import terminé : ' + ', '.join(msg_parts))

        try:
            historique = ImportHistorique(
                session_id=session_id,
                status='SUCCESS' if result['success'] else 'ERROR',
                total_lignes=result['total'],
                lignes_importees=result['importes'],
                lignes_erreur=result['erreurs'],
                importe_par=utilisateur,
                message_erreur='; '.join(result['messages']) if not result['success'] else ''
            )
            if hasattr(fichier, 'name') and fichier.name:
                historique.fichier.save(fichier.name, fichier, save=False)
            historique.save()
        except Exception as e:
            logger.error(f"Erreur création historique: {e}")

    except Exception as e:
        logger.error(f"Erreur lors de l'import: {e}", exc_info=True)
        result['success'] = False
        result['messages'].append(f"Erreur système: {str(e)}")
        try:
            historique = ImportHistorique(
                session_id=session_id,
                status='ERROR',
                total_lignes=result['total'],
                lignes_importees=0,
                lignes_erreur=result['total'],
                importe_par=utilisateur,
                message_erreur=str(e)
            )
            historique.save()
        except Exception as e2:
            logger.error(f"Erreur création historique (secondaire): {e2}")

    return result


def exporter_excel(queryset, filename='resultats.xlsx'):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Résultats"

    entetes = [
        'Numéro', 'Nom', 'Prénom', 'Date naissance', 'Sexe',
        'Wilaya', 'Moughataa', 'Établissement', 'Série', 'Centre',
        'Moyenne', 'Mention', 'Décision', 'Classement', 'Observations'
    ]
    ws.append(entetes)

    for c in queryset.iterator():
        ws.append([
            c.numero_candidat, c.nom, c.prenom,
            c.date_naissance.strftime('%d/%m/%Y') if c.date_naissance else '',
            c.get_sexe_display() if c.sexe else '',
            c.wilaya or '', c.moughataa or '', c.etablissement or '',
            c.serie or '', c.centre or '',
            float(c.moyenne) if c.moyenne else '',
            c.get_mention_display() if c.mention else '',
            c.get_decision_display() if c.decision else '',
            c.classement or '', c.observations or '',
        ])

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def exporter_csv(queryset, filename='resultats.csv'):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    writer = csv.writer(response)
    writer.writerow([
        'Numéro', 'Nom', 'Prénom', 'Date naissance', 'Sexe',
        'Wilaya', 'Moughataa', 'Établissement', 'Série', 'Centre',
        'Moyenne', 'Mention', 'Décision', 'Classement', 'Observations'
    ])

    for c in queryset.iterator():
        writer.writerow([
            c.numero_candidat, c.nom, c.prenom,
            c.date_naissance.strftime('%d/%m/%Y') if c.date_naissance else '',
            c.get_sexe_display() if c.sexe else '',
            c.wilaya or '', c.moughataa or '', c.etablissement or '',
            c.serie or '', c.centre or '',
            float(c.moyenne) if c.moyenne else '',
            c.get_mention_display() if c.mention else '',
            c.get_decision_display() if c.decision else '',
            c.classement or '', c.observations or '',
        ])

    return response


class PreviewImportData:
    entetes = []
    colonnes = {}
    data = []
    raw_data = []
    stats = {}
    session_id = None
    fichier = None

    def __init__(self, session_id, fichier):
        self.session_id = session_id
        self.fichier = fichier
        self._load()

    def _load(self):
        try:
            wb = openpyxl.load_workbook(self.fichier, read_only=True, data_only=True)
            ws = trouver_sheet_avec_donnees(wb)

            lignes_brutes = list(ws.iter_rows(values_only=True))
            if lignes_brutes:
                ligne_entete = None
                start_idx = 0
                mots_cles = ['candidat', 'nom', 'prenom', 'numero', 'moyenne', 'note', 'wilaya', 'serie', 'decision', 'naissance', 'lieu', 'etablissement', 'centre', 'dossier', 'nodoss', 'datn']
                for i, row in enumerate(lignes_brutes):
                    cellules = [str(c).strip() if c else '' for c in row]
                    cellules_non_vides = [c for c in cellules if c]
                    if any(any(mot in c.lower() for mot in mots_cles) for c in cellules_non_vides):
                        ligne_entete = cellules
                        start_idx = i + 1
                        break

                if not ligne_entete:
                    ligne_entete = [str(c).strip() if c else '' for c in lignes_brutes[0]]
                    start_idx = 1

                self.entetes = ligne_entete
                self.colonnes = detecter_colonnes(self.entetes)

                raw_rows = []
                for row in lignes_brutes[start_idx:]:
                    if any(c is not None for c in row):
                        raw_rows.append(row)
                self.raw_data = raw_rows

                self.data = []
                for row in raw_rows[:100]:
                    row_dict = {}
                    for i, entete in enumerate(self.entetes):
                        val = row[i] if i < len(row) else None
                        if val is None or (isinstance(val, str) and val.strip() == ''):
                            val = '-'
                        row_dict[entete] = val
                    self.data.append(row_dict)

                valeurs_moyennes = []
                index_moy = None
                for i, e in enumerate(self.entetes):
                    if self.colonnes.get(e) == 'moyenne':
                        index_moy = i
                        break

                if index_moy is not None:
                    for row in raw_rows:
                        val = row[index_moy] if index_moy < len(row) else None
                        try:
                            valeurs_moyennes.append(float(str(val).replace(',', '.')))
                        except (ValueError, TypeError):
                            pass

                champs_trouves = set(
                    v for v in self.colonnes.values()
                    if v in COLONNES_MAPPING
                )
                self.stats = {
                    'total_lignes': len(raw_rows),
                    'colonnes_trouvees': len(self.colonnes),
                    'colonnes_reconnues': len(champs_trouves),
                    'avec_moyenne': len(valeurs_moyennes),
                }
        except Exception as e:
            self.erreur = str(e)
            logger.error(f"Erreur preview: {e}", exc_info=True)
