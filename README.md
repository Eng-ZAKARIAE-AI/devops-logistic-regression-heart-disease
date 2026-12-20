# Heart Disease · DevOps et MLOps sur Azure

[Guide complet et analyse des écarts](docs/guide.md) · [Rapport PDF local](docs/rapport.pdf) · [Architecture SVG](docs/architecture.svg)

![Architecture CI/CD Azure](docs/architecture.svg)

## Démarrage rapide

Avec Python 3.13 dans un environnement virtuel, depuis un clone Git, exécuter les commandes suivantes.

```sh
python -m pip install -r requirements.txt -r requirements-test.txt dvc
dvc pull
python src/train.py
python -m pytest tests
docker build -t heart:local .
docker run --rm -p 127.0.0.1:5000:5000 heart:local
```

Ouvrir http://127.0.0.1:5000 avec les valeurs fictives proposées. Le [guide Azure](docs/guide.md) détaille la configuration, les tests navigateur, le déploiement GitHub Actions, le retour arrière et la destruction.

## Démonstration

![Prédiction après correction](screenshots/recovery.png)

## Livraison

Les changements passent par develop puis par une pull request vers main. Les tests et le Quality Gate SonarQube Cloud conditionnent la publication dans GHCR et le déploiement Azure. Consulter les [exécutions GitHub Actions](https://github.com/Eng-ZAKARIAE-AI/devops-logistic-regression-heart-disease/actions).
## Réentraînement automatique

Le workflow restaure le registre MLflow du dernier push validé sur main (artefact mlflow-state, 90 jours). Les modifications de données, de training.json, de src/ ou de requirements.txt entraînent un candidat. Une PR documentaire réutilise le modèle et le push documentaire est ignoré.

| Version | Commit | Données | Configuration |
| --- | --- | --- | --- |
| v1 | ad36409 | D1, 303 lignes | C1, lr 0.1, 2000 époques |
| v2 | c106325 | D2, 575 lignes | C1, lr 0.1, 2000 époques |
| v3 | bed8502 | D2, 575 lignes | C2, lr 0.05, 1000 époques |

Dans un clone séparé, extraire le commit indiqué puis suivre les étapes locales avec Python 3.13. Installer aussi mlflow==3.18.2 et définir MLFLOW_TRACKING_URI=sqlite:///experiments.db et GITHUB_SHA au SHA complet pour activer le suivi.

Le stockage DVC demo est inclus dans Git. D2 ajoute à Cleveland 272 lignes de processed.hungarian.data du [jeu Heart Disease de l’UCI](https://archive.ics.uci.edu/dataset/45/heart+disease) (Janosi et al., CC BY 4.0). On conserve la première occurrence de chaque combinaison des 13 attributs puis les lignes avec au moins 11 valeurs présentes sur 14. Ces ajouts servent uniquement à l’entraînement.

Le test garde les mêmes 61 observations. Seuls les candidats à perte finie et F1 macro ≥ 0,75 entrent dans HeartLogisticRegression. Un refus reste dans l’artefact evidence et interrompt la livraison. Comparer model_version de GET /model-card et POST /predict avec example.json. Projet pédagogique sans usage clinique.
