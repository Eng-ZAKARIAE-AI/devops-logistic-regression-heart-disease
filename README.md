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
