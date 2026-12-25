# FFP · story « spectacle de gymnastique » (v2)

1080x1920, 30 i/s, 10 s, sans son. Intro en trois panneaux, puis ruban de GR autour de la gymnaste, titre en salto, date et heure.

- Textes : `story.json`. Remplir `lieu` ajoute une ligne animée ; vérifier alors la zone basse avec `--stills`.
- Rendu : `node render.js` écrit `out/ffp-story-spectacle-gymnastique-v2.mp4` ; `--stills` sort des images de contrôle.
- Photos non versionnées (élèves mineures, dépôt public). Drive, dossier carrousel-gymnastique, à copier dans `assets/` :
  `ffp-gym-14` → `photo-gym.jpg`, `ffp-gym-10` → `photo-ponts.jpg`, `ffp-gym-04` → `photo-equilibre.jpg`, `ffp-gym-09` → `photo-coach.jpg`.
- Détourage : `python3 detourage.py assets` (OpenCV, en local) écrit `assets/gymnaste-cut.png`.
