# Lost & Found Smart System

Une photo suffit pour lancer une recherche parmi les objets trouvés sur le campus. L’application classe les annonces et montre les indices qui rapprochent deux images. La personne qui restitue l’objet peut ensuite demander au propriétaire un détail connu de lui seul.

**[Voir la démo en 1 min 10](https://github.com/ot6Sj/lost-found-smart-system/raw/refs/heads/main/Presentation/Lost%20and%20Found%20-%20Demo%20FR.mp4)** · [Diapositives en PDF](Presentation/Lost%20and%20Found%20-%20Diapositives.pdf) · [PowerPoint avec les deux vidéos](https://github.com/ot6Sj/lost-found-smart-system/raw/refs/heads/main/Presentation/Lost%20and%20Found%20-%20Soutenance%20avec%20demo.pptx) · [Rapport de projet](Rapport/Lost%20and%20Found%20-%20Rapport%20de%20projet.pdf)

[![Comparaison de deux boîtes ONDE sur des fonds différents. L’interface relie les détails du motif imprimé et affiche les scores de couleur, de forme et de détails.](Video%20-%20Assets/Apercu.jpg)](Presentation/Lost%20and%20Found%20-%20Demo%20FR.mp4)

## Reproduire la démonstration

1. Démarrez l’application en suivant les instructions ci-dessous. Ouvrez **Workbench** pour accéder à **L’Établi (Vision Lab)**.
2. Chargez [ONDE-perdu.png](Video%20-%20Assets/ONDE-perdu.png) dans **Photo A**. Gardez le mode **AUTO** et la balance des blancs activée. Comparez l’histogramme de la photo entière à celui de la découpe.
3. Chargez [ONDE-trouve.jpg](Video%20-%20Assets/ONDE-trouve.jpg) dans **Photo B** et cliquez sur **Comparer A ↔ B**.

Sur cette paire de démonstration, OpenCV retient **55 correspondances réparties sur 25 zones**. L’interface trace jusqu’à 12 liens pour garder le dessin lisible. Toutes les zones participent au calcul.

| Indice | Similarité | Poids dans le score visuel |
| --- | ---: | ---: |
| Couleur | 80,29 % | 45 % |
| Forme | 95,68 % | 20 % |
| Détails locaux | 100 % | 35 % |

Le score visuel atteint **90,27 %**. Il compte pour 80 % du résultat final. Le lieu et la date comptent chacun pour 10 % et prennent la valeur neutre de 50 % dans l’Établi. On obtient donc **82,21 %** de similarité globale.

Deux exemplaires du même emballage peuvent présenter exactement le même motif. Le score aide à choisir les annonces à vérifier. Il ne prouve pas la propriété de l’objet.

## Démonstration sur un autre PC

**Sous Windows 64 bits**, lancez `START-DEMO.cmd` à la racine du projet. À partir des sources, la première exécution demande Python 3.12 x64, Node.js, npm et une connexion Internet. Le script `SETUP-DEMO.cmd` installe les dépendances, vérifie les poids de [CLIP ViT-B/32](https://huggingface.co/Xenova/clip-vit-base-patch32) et compile l’interface. Après cette installation, le serveur peut fonctionner hors ligne sur [127.0.0.1:8765](http://127.0.0.1:8765).

Le dépôt contient 26 photos d'exemple. Au démarrage, le script importe automatiquement les 13 images de [Photos/Found](Photos/Found) pour créer les annonces. Dans **Find mine**, chargez une autre vue depuis [Photos/Search](Photos/Search), par exemple [watch2.jpeg](Photos/Search/watch2.jpeg), puis lancez la recherche en mode **Auto-detect**.

**Avec le ZIP privé**, extrayez tout le contenu sur le disque local avant d’ouvrir `START-DEMO.cmd`. L’archive Windows x64 inclut son propre interpréteur, les poids et les deux séries de photos. Les fichiers `Photos/Found` alimentent la galerie locale. Utilisez `Photos/Search` pour lancer les recherches. Le [guide de démonstration](DEMO.txt) propose un exemple avec les deux montres.

### Recherche par catégorie

Dans **Find mine**, le mode **Auto-detect** utilise CLIP localement pour identifier la catégorie. Si plusieurs catégories sont proches, il compare aussi la photo aux images de la galerie. Si le résultat reste ambigu, choisissez une catégorie. Une recherche manuelle utilise directement la catégorie sélectionnée.

Seules les annonces de cette catégorie sont ensuite classées par OpenCV. Le curseur agit sur la similarité au sein de la catégorie. Le pourcentage affiché reste celui de la comparaison OpenCV. Le filtrage CLIP est une fonctionnalité de la recherche v2, distincte du protocole gelé. Les photos locales de démonstration ne mesurent pas les performances sur un jeu indépendant.

## Démarrage local en développement

Utilisez deux terminaux PowerShell à la racine du dépôt. La configuration testée utilise **Python 3.12 64 bits**, Node.js et npm.

### API FastAPI

**Première installation** — Depuis la racine du dépôt, créez l’environnement une seule fois. Si Python 3.12 ne figure pas dans `py -0p`, remplacez `py -3.12` par le chemin complet de son exécutable.

```powershell
if (-not (Test-Path .\backend\.venv)) {
    py -3.12 -m venv .\backend\.venv
}
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
.\backend\.venv\Scripts\python.exe backend\install_clip.py
```

**Lancement de l’API** — À chaque démarrage, depuis la racine du dépôt, utilisez directement le Python de l’environnement existant.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe seed_demo.py
.\.venv\Scripts\python.exe -m uvicorn search_v2:app --reload --port 8000
```

Si l’import de `ArgsKwargs` échoue, vérifiez la version avec `.\.venv\Scripts\python.exe --version` depuis `backend`. Un fichier `_pydantic_core.cp312-win_amd64.pyd` nécessite Python 3.12. Pour changer de version, arrêtez l’API et créez un environnement séparé afin de ne pas mélanger les extensions compilées.

L’API initialise SQLite au premier démarrage. Consultez [la documentation interactive](http://127.0.0.1:8000/docs) ou [l’état du service](http://127.0.0.1:8000/health).

La clé JWT fournie sert au développement local. Avant tout déploiement, définissez une valeur aléatoire privée pour `SECRET_KEY` dans `backend/.env`. Git ignore ce fichier, la base de données et les images importées dans `backend/storage/`.

### Interface React

```powershell
Set-Location frontend
npm ci
npm run dev
```

Ouvrez [localhost:5173](http://localhost:5173). Vite transmet les requêtes de l’interface à l’API sur le port 8000.

## Fonctionnement

- **Localisation** · Le système cherche le contour de l’objet et crée un masque pour limiter l’influence du décor. Si la localisation échoue, il demande un clic sur l’objet.
- **Description** · L’analyse combine un histogramme HSV, les couleurs en espace Lab, les propriétés du contour et les points caractéristiques ORB. SIFT prend le relais si une image contient trop peu de points ORB.
- **Comparaison** · RANSAC vérifie la cohérence géométrique des correspondances. Le classement des annonces tient aussi compte de la catégorie, du lieu et de la date.

Le code de vision se trouve dans [backend/vision](backend/vision), l’API dans [backend/app](backend/app) et l’interface dans [frontend/src](frontend/src).

## Tests et évaluation

Exécutez ces commandes depuis la racine du dépôt après l’installation.

```powershell
Push-Location backend
.\.venv\Scripts\python.exe -m pytest -q
Pop-Location
npm --prefix frontend run build
.\backend\.venv\Scripts\python.exe evaluation/evaluate.py --csv evaluation/ground_truth.csv --images evaluation/dataset
```

Le [jeu d’exemple](evaluation/dataset) contient 12 images synthétiques de deux objets. Il permet de vérifier le fonctionnement des scripts. La paire ONDE sert uniquement à la démonstration.

Le dossier `Photos/` contient les 24 photos de calibration et une paire supplémentaire (carnet), utilisées pour la démonstration. Le script de calibration accepte un dossier local via `--photos-dir`. Les photos du test indépendant restent hors du dépôt. Le [protocole préenregistré](FROZEN.md) définit les mesures du test indépendant. Avant toute évaluation, [eval_heldout.py](evaluation/eval_heldout.py) vérifie que `backend/vision` et `backend/app` correspondent au tag [frozen-heldout-v1](https://github.com/ot6Sj/lost-found-smart-system/tree/frozen-heldout-v1).

## Supports de soutenance

Le [PowerPoint](Presentation/Lost%20and%20Found%20-%20Soutenance%20avec%20demo.pptx) contient 11 diapositives. Téléchargez-le pour lire le film d’introduction à la diapositive 3 et la démonstration à la diapositive 10. La voix française du film a été générée avec ElevenLabs (Hugo).

La [démonstration MP4](Presentation/Lost%20and%20Found%20-%20Demo%20FR.mp4) est silencieuse pour permettre un commentaire en direct. Pour répéter, ouvrez le [prompteur](Presentation/Prompteur%20FR.html) dans un navigateur depuis le dossier local `Presentation`, à côté du MP4. Le [texte minuté au format SRT](Presentation/Narration%20-%20Demo%20FR.srt) est également disponible.
