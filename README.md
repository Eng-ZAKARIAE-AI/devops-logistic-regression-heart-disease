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

Une fois le conteneur lancé, ouvrir [CardioLab](http://127.0.0.1:5000/). Le [guide Azure](docs/guide.md) détaille la configuration, les tests navigateur, le déploiement GitHub Actions, le retour arrière et la destruction.

## Interfaces utilisateur

**Démonstration pédagogique uniquement.** Utiliser des données fictives. Le résultat du modèle ne constitue pas un diagnostic médical.

### CardioLab · Interface intégrée à Flask

1. Dans **Paramètres cliniques**, conserver les 13 valeurs proposées ou modifier un champ pour comparer les résultats.
2. Cliquer sur **Lancer la prédiction**. Le panneau **Prédiction** affiche la classe, son libellé et les 12 premiers caractères de la version du modèle.
3. Lire la barre de score. Elle indique toujours la probabilité attribuée à la classe 1, même lorsque le modèle prédit la classe 0. À partir de 50 %, le modèle prédit la classe 1.

**À propos du modèle** explique le seuil de décision. Le bouton de pause suspend les animations du cœur. **Réinitialiser** restaure les valeurs initiales et efface le résultat.

Pour reproduire le [test navigateur](scripts/browser_test.py), lancer une prédiction avec un âge de 55 ans, vider le champ âge et relancer, puis saisir à nouveau 55 et relancer.

| 1. Prédiction valide | 2. Âge manquant | 3. Après correction |
| --- | --- | --- |
| ![Résultat avec un âge de 55 ans](screenshots/valid.png) | ![Erreur de validation du champ âge](screenshots/error.png) | ![Résultat après correction de l’âge](screenshots/recovery.png) |

### Streamlit · Interface optionnelle

Garder le conteneur Flask en cours d’exécution. Dans un second terminal, depuis la racine du dépôt et avec le même environnement virtuel activé, lancer [l’application Streamlit](ui/app.py).

```sh
python -m streamlit run ui/app.py
```

Ouvrir [Streamlit](http://localhost:8501/). L’interface vérifie la disponibilité de l’API via `GET /health`. Cliquer sur **Lancer la prédiction** pour afficher le logit brut, la probabilité et la classe prédite.

Par défaut, Streamlit utilise `http://localhost:5000`. Si Flask écoute sur un autre port, définir `HEALTH_URL` et `API_URL` avant le lancement avec les URL complètes de `/health` et `/predict` respectivement.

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
