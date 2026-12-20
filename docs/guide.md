# Guide de démonstration Azure

## État par rapport à bestion-prof.md

| Attendu | Résultat observé | À prouver sur les services distants |
|---|---|---|
| Application et modèle | Page Flask, 13 entrées, health, prédiction et fiche cohérentes. F1 macro 0,869 | URL et test depuis une autre machine |
| Qualité | 20 tests, 87 % de couverture avec entraînement, Playwright et Docker réussis | PR, refus puis succès Sonar et tests |
| Livraison | Actions, tag SHA-tentative, déploiement par digest, smoke test | GHCR et pod actif, rollback |
| Infrastructure | 8 ressources créées, second plan sans changement, K3s Ready | Captures originales, remplacement de pod et destruction |
| Bonus | DVC local vérifié, intégration MLflow et règles Prometheus préparées | Exécuter A/B, refus, dashboard et alerte |
| Rapport | [PDF local](rapport.pdf) et captures Playwright | Ajouter les liens publics et preuves datées |

## Exécution locale

Python 3.13, Git, Docker Desktop et un environnement virtuel activé. Depuis la racine, après clonage du dépôt Git, exécuter les commandes suivantes.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-test.txt dvc
python -m playwright install chromium
dvc pull
python -m coverage run --source=src,api src/train.py
python -m pytest --cov=api --cov=src --cov-append --cov-report=term --cov-report=xml
python -m scripts.local_check
docker build -t heart:local .
docker run -d --name heart-demo -p 127.0.0.1:5000:5000 heart:local
python scripts/smoke.py http://127.0.0.1:5000
```

Ouvrir http://127.0.0.1:5000 et cliquer sur Prédire. Avec example.json, la version D1/C1 locale renvoie la classe 0 et un score de 47,6 % pour la classe 1. Vider age, vérifier le rejet, remettre 55 et réessayer. Utiliser uniquement des données fictives. Arrêter avec `docker rm -f heart-demo`. Sans Docker, lancer `python -m flask --app api.server run`. L’interface Streamlit historique est facultative.

Source [UCI Heart Disease, Cleveland](https://archive.ics.uci.edu/dataset/45/heart+disease), Janosi, Steinbrunn, Pfisterer et Detrano, CC BY 4.0. Les valeurs ? sont imputées après séparation. La cible est réduite à 0 ou 1. Voir le rapport pour les mesures et l’hypothèse de budget. Le disque de 32 Gio couvre système, images et stockage local. Confirmer le prix et les quotas avec son abonnement.

## Infrastructure

Installer Terraform et Azure CLI. Vérifier l’abonnement et les fournisseurs Microsoft.Compute et Microsoft.Network. La région southafricanorth et la taille Standard_B2als_v2 sont modifiables. Utiliser une clé publique existante. Le NSG ouvre seulement HTTP à Internet, sans SSH public. Pour des données réelles, cette démo HTTP est inadaptée.

```powershell
az login
$env:ARM_SUBSCRIPTION_ID = az account show --query id -o tsv
$env:TF_VAR_ssh_public_key = Get-Content "$HOME/.ssh/id_ed25519.pub"
terraform -chdir=infra init
terraform -chdir=infra validate
terraform -chdir=infra plan '-out=demo.tfplan'
# Les commandes suivantes créent des ressources facturables
terraform -chdir=infra apply demo.tfplan
terraform -chdir=infra plan
terraform -chdir=infra output
```

Attendre la fin de cloud-init. Sur Azure Portal, VM heart-k3s, Run command, RunShellScript, vérifier `/usr/local/bin/k3s kubectl get nodes`. Conserver le state local pour la destruction. Le second plan doit être vide.

## GitHub et CI/CD

1. Créer le dépôt public, vérifier son accès en navigation privée et examiner les anciennes captures avant publication. Travailler sur develop puis PR vers main. Protéger main contre les push directs et exiger le job quality. Les PR externes sans jeton Sonar ne passent pas le contrôle.
2. Importer le dépôt dans SonarQube Cloud en analyse CI, désactiver Automatic Analysis et activer Enable secretless analysis for GitHub Actions. Le job quality obtient une identité OIDC temporaire. Définir et capturer les seuils proposés sur nouveau code, couverture au moins 80 % et duplication au plus 3 %. Désactiver l’exemption des petits changements pour la démonstration. Introduire une assertion fausse en PR puis la corriger. Faire refuser une modification insuffisamment testée puis la couvrir. Conserver les liens et vérifier que release reste ignoré.
3. Pour l’environnement GitHub production limité à main, fédérer une identité Microsoft Entra avec GitHub OIDC, sujet `repo:OWNER/REPO:environment:production`, audience `api://AzureADTokenExchange`. Autoriser la lecture de la VM et Microsoft.Compute/virtualMachines/runCommand/action au niveau du scope Terraform. Renseigner AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID et APP_URL avec la sortie url sans barre finale. Aucune clé privée dans Git.
4. Autoriser la publication GHCR par Actions. Pour une image privée, provisionner dans default le secret de type docker-registry ghcr-read avec un jeton limité à read:packages, via un canal sécurisé. Une image publique peut être tirée anonymement. Au premier push le paquet peut être privé. Une fois les droits réglés, relancer le job en échec.
5. Fusionner vers main. Comparer le SHA de /model-card, le tag GHCR, le digest du job release et les imageID des pods. Pour une image multi-architecture, vérifier aussi le digest de la plateforme. Depuis un autre poste, lancer `python scripts/smoke.py URL` avec l’URL de Terraform.

## Tests du cluster et nettoyage

Dans RunShellScript sur la VM, après deux livraisons réussies, exécuter par étapes et capturer chaque résultat.

```sh
k() { /usr/local/bin/k3s kubectl "$@"; }
k get pods -l app=heart -o wide
k delete pod "$(k get pods -l app=heart -o jsonpath='{.items[0].metadata.name}')"
k rollout status deployment/heart
k get pods -l app=heart -o wide
k rollout history deployment/heart
k rollout undo deployment/heart
k rollout status deployment/heart
```

Relancer le smoke test externe et vérifier la version précédente. Archiver les preuves puis exécuter localement `terraform -chdir=infra destroy` après vérification du plan. Supprimer séparément les droits de fédération et images devenus inutiles.

## Bonus

DVC utilise dvc-store comme stockage local versionné avec Git pour ce petit fichier public. Pour A, ajouter des exemples autorisés, exécuter `dvc add data/heart.data` puis `dvc push`, modifier dataset_version en D2 et versionner la référence et dvc-store. Pour B, garder D2, passer à C2 et modifier epochs. Un push documentaire seul sur main est ignoré. Les autres push applicatifs réentraînent le modèle. Chaque exécution CI archive sa propre base MLflow experiments.db et les artefacts dans evidence, sans registre centralisé. Le candidat doit atteindre F1 macro ≥ 0,75. Essayer un seul epoch et vérifier le score avant de conclure à un refus. En cas de refus, quality bloque release et la version en ligne reste inchangée. Comparer /model-card et /predict. Pour reproduire, extraire le commit, lancer dvc pull puis le script d’entraînement.

## Monitoring sur K3s

Le workflow manuel [Heart monitoring](../.github/workflows/monitoring.yml) utilise Azure OIDC sur main. Dans Actions, choisir Run workflow. Les modes status, install, test et install-and-test consultent ou modifient uniquement la supervision dans le namespace default. Le test envoie cinq objets JSON vides au Service heart et deux exemples valides. Il ne redéploie pas le modèle.

Prometheus découvre les adresses des pods Ready via heart-metrics et interroge /metrics toutes les 2 s. La règle HeartRejected additionne les augmentations des compteurs HTTP 400 sur 60 s. L’alerte passe à firing à partir de cinq rejets et revient à inactive après expiration de la fenêtre. Le test vérifie aussi le compteur brut, la série ALERTS via Grafana et les deux cibles. Les notifications externes ne sont pas configurées.

Grafana et Prometheus restent internes à la VM. Depuis un poste ayant un accès autorisé au cluster et un contexte kubectl configuré, lancer dans deux terminaux séparés les commandes suivantes.

```sh
kubectl -n default port-forward svc/heart-grafana 3000:3000
kubectl -n default port-forward svc/heart-prometheus 9090:9090
```

Ouvrir [Heart API](http://127.0.0.1:3000/d/heart/heart-api) et [les alertes](http://127.0.0.1:9090/alerts). Le compte Grafana admin utilise la clé password du Secret Kubernetes heart-grafana-admin, généré sur la VM. Ne pas afficher sa valeur dans les journaux ou les captures. Capturer les graphiques sur 15 minutes, avec les heures UTC du workflow. Pour les tests après le délai de conservation, relancer le mode test. Le stockage local Prometheus est limité à 7 jours ou environ 1 Go. La destruction de la VM supprime les données locales.
