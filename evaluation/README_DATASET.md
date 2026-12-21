# Protocole de dataset et galerie d'échecs

## Structure attendue
Placez vos photos dans `evaluation/dataset/` et référencez-les dans `evaluation/ground_truth.csv` :

```csv
filename,object_id,category,role,scenario,bbox_x,bbox_y,bbox_w,bbox_h
sac_01_ref1.jpg,sac_01,sac_a_dos,ref,fond_uni,120,80,320,380
sac_01_q1.jpg,sac_01,sac_a_dos,query,angle_diff,100,90,300,360
```

## Objectif recommandé (Dossier v2)
- 5 catégories pilotes : `sac_a_dos`, `telephone`, `portefeuille`, `cles`, `bouteille`
- 10 objets physiques × 6 photos = **300 photos** (2 `ref`, 4 `query` en conditions variées)
- Séparation **calibration (20 objets)** / **test (30 objets)** par objet physique, jamais par photo.

## Scénarios à couvrir
1. `fond_uni` — Référence propre
2. `fond_charge` — Bureau encombré / texture proche de l'objet
3. `angle_diff` — Rotation ou perspective modérée
4. `lumiere_jaune` — Éclairage chaud (test de la balance gray-world)
5. `objet_uni` — Objet sans texture (test de renormalisation sans ORB)
6. `flou` — Photo légèrement floue (test d'alerte qualité)

## Galerie d'échecs (pour le rapport)
Documentez 5 à 6 cas d'erreur :
- Photo + masque produit + boîte GT
- Méthode fautive vs méthode de secours
- Explication courte (reflet, fond de même teinte, objet uni, angle excessif)
