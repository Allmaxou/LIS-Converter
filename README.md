# Convertisseur LIS AS/400

Application web **100 % locale** : colle un texte ou dépose un PDF de laboratoire sous-traitant, nettoie et normalise le
contenu, le découpe en lignes fixes et le prépare pour le LIS (AS/400). Aucun appel externe, aucune IA : des règles fixes,
donc la même entrée donne toujours la même sortie.

## Organisation du code

```
lis-converter/
├── Dockerfile, docker-compose.yml, .dockerignore, .env.example
├── requirements.txt (+ requirements-dev.txt pour les tests), run.sh, run.bat
├── backend/
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py              assemble l'API et sert le front
│   │   ├── settings.py          chemins et limites
│   │   ├── schemas.py           modèles des requêtes
│   │   ├── rules_config.json    TOUTES les règles : préfixe, gabarits, symboles, accents, références
│   │   ├── api/                 une route par domaine (config, pdf, format+export, reference)
│   │   └── core/                moteur métier, sans FastAPI
│   │       ├── config.py        lecture des règles, gabarits
│   │       ├── lab_rules.py     règles propres à un laboratoire
│   │       ├── characters.py    translittération, majuscules, caractères non encodables
│   │       ├── wrapping.py      découpage, lignes vides, blocs
│   │       ├── numbers.py       contrôle d'intégrité des nombres
│   │       ├── changes.py       journal « ce qui a changé »
│   │       ├── pipeline.py      enchaîne les étapes (format_text)
│   │       ├── pdf.py           extraction pdfplumber
│   │       └── references.py    « Votre référence : … »
│   └── tests/                   un fichier de tests par module
└── frontend/
    ├── index.html
    ├── css/    theme, base, layout, components, editor
    └── js/     un rôle par fichier (modules ES) :
        main.js (démarrage) · tour/ (guide) · actions.js · api.js · state.js · elements.js · dom.js · theme.js
        analysis.js + numbers.js (logique pure) · editor.js · output.js · alerts.js · blocks.js
        changes.js · reference.js · pdf.js
```

## Installation (Python 3.10+)

```bash
cd lis-converter
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate

# En cas de refus sous PowerShell :
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\activate

pip install -r requirements.txt
```

Serveur hors-ligne : sur un poste connecté, `pip download -r requirements.txt -d wheels/`, puis sur le serveur
`pip install --no-index --find-links wheels -r requirements.txt`.

## Lancement

```bash
./run.sh                    # http://127.0.0.1:8000
./run.sh 0.0.0.0 8000       # accessible depuis le réseau interne
```
Équivalent : `cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` (Windows : `run.bat`).
Documentation de l'API : `/api/docs`, désactivée par défaut (`LIS_API_DOCS=1`, ou `API_DOCS=1` dans `.env` avec Docker). Tests : `pip install -r requirements-dev.txt` puis `cd backend && python -m pytest`.

## Lancement avec Docker

```bash
docker compose up -d --build
```
Puis http://127.0.0.1:8000. Pour un autre port ou l'ouverture au réseau interne : copier `.env.example` en `.env`
(`PORT=8101`, `BIND=0.0.0.0`).

| Besoin | Commande |
|---|---|
| Arrêter / logs | `docker compose down` / `docker compose logs -f` |
| Après modification du code | `docker compose up -d --build` |
| Après modification de `rules_config.json` | rien (monté en lecture seule, relu à chaque requête) |

Serveur sans internet : `docker save lis-converter:latest -o lis-converter.tar`, puis `docker load -i lis-converter.tar` et
`docker compose up -d` sur le serveur.

## Configuration (`backend/app/rules_config.json`)

| Clé | Rôle |
|---|---|
| `line_prefix` | **variable unique** : caractère placé en colonne 1 de chaque ligne (actuellement `è`). Un profil peut la surcharger avec `prefix`. |
| `profile_defaults` / `profiles` | `width` (colonne 1 comprise), `block_size` (lignes par bloc, ligne blanche entre deux blocs), `max_lines`, `pad`, `overflow` (`wrap` / `truncate`), `reflow`, `max_blank_lines`, `encoding`, `line_ending`, `translit_accents`, `translit_symbols`, `keep_chars`, `uppercase` |
| `labs` | par labo : `drop_line_patterns`, `replacements`, `stop_at`, `default_profile` (un seul labo : le sélecteur est masqué) |
| `symbols` / `accents` | tables de translittération |
| `reference.patterns` | regex (groupes `base` et `suffix`) de la référence d'échantillon |

Le repère de colonne 1 est ajouté **après** la normalisation : il n'est jamais translittéré. Dans le gabarit ASCII, le fichier
`.txt` exporté passe alors en ISO-8859-1 (sur-ensemble de l'ASCII) pour que ce repère reste correct.

## Version
Source unique : `__version__` dans `backend/app/__init__.py`, affichée dans l'en-tête et renvoyée par `/api/config`.
À chaque mise à jour : incrémenter la version et compléter [CHANGELOG.md](CHANGELOG.md).

## Aides à la relecture
- **Référence** : détecte « Votre référence : 5510856 1 » (même avec « r‚f‚rence ») et « Uw referentie: 5693869 C » ; copie les 7 chiffres ou avec le suffixe.
- **Alertes** : n'apparaissent qu'en cas de problème (ligne trop longue, ligne en trop dans un bloc, repère manquant,
  caractère non compatible, **nombre absent ou modifié** par rapport au texte source, y compris après retouche manuelle).
- **Ce qui a changé** : liste dépliable des remplacements, suppressions et mises en page de la conversion.
- **Copier par bloc** : un bouton par bloc (✓ une fois copié) et « Copier le bloc suivant ».

## Points d'attention
- En HTTP sur le réseau interne, l'API presse-papiers est bloquée : l'appli bascule sur `execCommand('copy')`.
- Les PDF scannés ne sont pas lus (pas d'OCR). Les caractères `�` présents dans le texte source viennent de la source,
  pas de l'appli : ils sont supprimés et signalés.
- Les données ne sont ni stockées ni journalisées par l'appli (logs d'accès désactivés dans Docker, réponses de l'API en
  `Cache-Control: no-store`).
- Pas d'authentification ni de HTTPS : réservé au poste local ou à un réseau interne de confiance (voir Sécurité).
