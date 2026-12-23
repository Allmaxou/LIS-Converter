# Journal des versions

Numérotation `MAJEUR.MINEUR.CORRECTIF` :
- **MAJEUR** : changement du format de sortie AS/400 (largeur, blocs, encodage…) ;
- **MINEUR** : nouvelle fonction ou nouvelle règle (référence, labo, gabarit) ;
- **CORRECTIF** : correction sans changement de comportement attendu.

À chaque mise à jour : changer `__version__` dans `backend/app/__init__.py` et ajouter une entrée ci-dessous.

## 1.1.0 – 2026-12-23
- Référence : détection de « Uw referentie: 5693869 C » (néerlandais).
- Numéro de version affiché dans l'en-tête et renvoyé par `/api/config`.
- Sécurité : en-têtes CSP / nosniff / no-referrer, `no-store` sur l'API, `/api/docs` désactivée par défaut,
  dépendances figées, conteneur Docker en lecture seule avec limites mémoire et processus.
- Nettoyage : suppression de l'ancien moteur (`formatter.py`…) et de l'identification d'expéditeur non branchée.

## 1.0.0
- Version initiale.
