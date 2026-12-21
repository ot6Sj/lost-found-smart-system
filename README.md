# Lost & Found Smart System — v2 (« Vision d’abord »)

Application complète de recherche d’objets perdus et trouvés centrée sur la **vision par ordinateur explicable** : localisation par masque, extraction de caractéristiques sur le masque, appariement géométrique **ORB + RANSAC**, et page **Vision Lab** permettant de visualiser chaque étape du pipeline.

## Architecture

```
lost_found/
├── backend/
│   ├── app/                  # API FastAPI (auth JWT, objects, images, matches, claims, lab)
│   ├── vision/               # Paquet autonome (OpenCV, NumPy, scikit-learn)
│   │   ├── quality.py        # Flou (Laplacien), luminosité, résolution
│   │   ├── preprocessing.py  # Resize 800px, balance gray-world, flous, CLAHE
│   │   ├── localization/     # Otsu, Canny, GrabCut, K-means, Watershed, Manuel, Auto
│   │   ├── features/         # Histogramme HSV (39 cases), Lab, palette K-means, Hu, ORB, dHash
│   │   ├── matching/         # Similarités, filtres, ORB+RANSAC, pondération dynamique
│   │   ├── debug.py          # Images PNG base64 de chaque étape + lignes d'appariement
│   │   └── pipeline.py       # Points d'entrée analyze_image / segment_with_debug / compare_with_debug
│   ├── tests/test_vision.py  # Tests unitaires sur images synthétiques
│   └── requirements.txt
├── frontend/                 # React + Vite + Tailwind CSS
│   └── src/
│       ├── pages/VisionLab.jsx
│       ├── pages/DeclarePage.jsx
│       ├── pages/ObjectsPage.jsx
│       └── components/       # StepStrip, ScoreRing, PaletteBar
└── evaluation/
    ├── evaluate.py           # Comparatif des segmentations (IoU) + étude d'ablation (6 lignes)
    └── ground_truth.csv      # Gabarit de vérité terrain
```

## Démarrage rapide

### 1. Backend FastAPI

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Documentation interactive OpenAPI : `http://127.0.0.1:8000/docs`

### 2. Frontend React (Vision Lab)

```powershell
cd frontend
npm install
npm run dev
```

Ouvrir `http://localhost:5173`.

### 3. Tests unitaires vision

```powershell
cd backend
pytest tests/test_vision.py -v
```

### 4. Évaluation scientifique

Remplir `evaluation/dataset/` et `evaluation/ground_truth.csv`, puis lancer :

```powershell
python evaluation/evaluate.py --csv evaluation/ground_truth.csv --images evaluation/dataset
```

## Scénario de soutenance (2 minutes)

1. Ouvrir l’onglet **Vision Lab** et déposer la photo d’un objet.
2. Parcourir le bandeau d’étapes (gris, saturation, flou gaussien vs médian, Otsu, morphologie, contour, découpe, ORB). Basculer entre **Otsu** et **GrabCut** et lire l’**IoU** si une boîte `GT` est saisie.
3. Déposer une seconde photo de l’objet et cliquer sur **Comparer A ↔ B** pour afficher les inliers RANSAC (vert), rejetés (rouge) et le contour projeté par homographie.
4. Présenter le score décomposé (**Couleur / Forme / Détails ORB**) et rappeler la limite : *ressemblance visuelle, pas une certitude*.
