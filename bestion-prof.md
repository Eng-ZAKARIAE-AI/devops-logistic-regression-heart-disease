Mini projet Devops & MLOps

Choisissez un problème de machine learning et livrez une application web qui exécute une vraie prédiction. Des notes supplémentaires pour ceux qui rajoute la partie de réentraînement automatisé (CT) et le monitoring (prometheus/grafana).
Choisir un sujet réalisable
Classification des images, détecter ou segmenter des objets, analyser des avis, prévoir une valeur à partir de données tabulaires ou proposer une autre tâche. Précisez qui utilisera l’application, quelle entrée cette personne fournira et comment elle interprétera le résultat.
Exemple — Pour une analyse de sentiments, l’utilisateur saisit un avis/un texte et obtient une classe. Pour une détection, il charge une image et voit les objets encadrés. Prévoyez aussi les cas invalide et un message qui explique comment le corriger.
Cadrer le travail avant de développer
Données et modèle — Citez la source des données. Séparez les données d’entraînement et d’évaluation (test/valid). Vous pouvez utiliser un modèle préentraîné.
Mesurez la durée d’un essai et la mémoire nécessaire à l’inférence. Estimez le stockage et le coût d’hébergement sur la période de démonstration. Choisissez AWS ou un autre cloud compatible avec vos crédits. Réduisez la taille du jeu de données ou du modèle si nécessaire.
Architecture — Dessinez le chemin d’une requête depuis le navigateur jusqu’au modèle, puis celui d’une livraison depuis GitHub jusqu’au cluster. Indiquez où se trouvent l’image, les poids, les paramètres et les secrets.

Livrables
Dépôt GitHub public — Vérifiez son accès en navigation privée. Fournissez le lien, un README avec les prérequis, les commandes pour tester, construire, déployer, revenir à la version précédente et supprimer les ressources. Publiez les configurations et un exemple de variables sans valeurs sensibles.
Rapport PDF — Joignez l’URL web, un exemple à essayer, le schéma et les choix techniques. Pour chaque partie réalisée, insérez des captures d’écran lisibles et expliquées. Indiquez l’action, le résultat attendu, le résultat observé et le lien vers le code ou l’exécution. Masquez les secrets et les données personnelles.
Application web et modèle
Exposez une page web, une API de prédiction et une route de health,. L’API doit utiliser le modèle chargé et renvoyer sa version avec le résultat. Après déploiement, testez l’URL depuis une autre machine.
À montrer — Une entrée valide produit une prédiction visible. Une entrée vide ou incompatible renvoie une erreur 4xx explicite. La requête valide suivante réussit. Capturez la page avec son URL et les réponses de l’API.
Git, tests et qualité logicielle
Travaillez par branches (develop pendant le travail et main pour les déploiements en prod) et pull requests. À chaque pull request, GitHub Actions lance les tests unitaires du prétraitement, les tests d’intégration entre API et modèle, un test de bout en bout depuis la page et l’analyse SonarQube Cloud. Publiez la couverture et montrer les seuils du Quality Gate. Tout échec doit bloquer la livraison.
À montrer — Faites échouer un test, puis corrigez-le. Montrez aussi une condition du Quality Gate refusée puis satisfaite. Joignez les résultats avant et après, le lien de la pull request et la preuve qu’aucune image refusée n’a été déployée.
Docker et livraison continue
Après fusion sur la branche principale (main) et validation, construisez l’image, testez-la, publiez-la dans un registre et déployez-la automatiquement. Identifiez chaque livraison par un tag unique (Ou des Versions, par ex : 1.0.1, 2.3.0, etc). Automatisez ensuite un test de santé et une prédiction sur l’URL cloud (smoke test).
À montrer — Reliez le commit, l’exécution GitHub Actions, l’image du registre et celle du pod actif. Par exemple, le commit a13bc92 produit une image étiquetée a13bc92 dont l’empreinte correspond à celle du conteneur exécuté.
Infrastructure et Kubernetes
Décrivez avec Terraform les ressources cloud nécessaires au service. Un cluster Kubernetes géré ou un cluster léger sur une VM cloud convient. Versionnez le Deployment, le Service, l’accès externe, les sondes de disponibilité et de vie, les limites de ressources et les références aux secrets.
À montrer — Capturez le plan Terraform, l’application et un second plan sans changement. Supprimez un pod de test et montrez son remplacement. Déployez une nouvelle version, revenez à la précédente et vérifiez la prédiction. Documentez la destruction des ressources après évaluation.
Bonus et démonstration
Réentraînement automatique
Versionnez les données avec DVC et les expériences avec MLflow. Sur la branche principale, déclenchez le pipeline dès qu’une référence de données change ou que le code de l’architecture ou la configuration d’entraînement change. Un simple filtre sur les fichiers suivis suffit. Aucun lancement manuel entre la fusion et le déploiement réussi.
Scénario A — Partez du modèle v1 entraîné sur D1. Ajoutez des exemples, publiez D2 dans le stockage DVC et fusionnez sa référence Git en gardant la configuration C1. Le pipeline récupère D2, valide les données, entraîne, évalue, enregistre v2 et déploie v2 si les contrôles passent.
Scénario B — Conservez D2 et changez uniquement la configuration, par exemple la profondeur maximale de 5 à 8, ou modifiez l’architecture. Le pipeline crée une nouvelle expérience et déploie v3 après validation. Une modification isolée du README doit laisser v3 en service sans réentraînement.
Échec contrôlé — Fixez à l’avance une règle de promotion adaptée à la tâche. Si le candidat échoue, conservez son résultat dans MLflow et gardez la version stable en ligne. Montrez le refus et vérifiez la version servie.
Fiche du modèle en service
Exposez GET /model-card sur l’URL cloud. Générez la fiche à partir des métadonnées de l’artefact chargé par l’API. Après chaque livraison ou retour arrière, model_version doit correspondre à la réponse de POST /predict. Exemple de réponse JSON pour le scénario B :
{"model_version":"v3", "architecture":"RandomForestClassifier",
"config":"C2", "params":{"max_depth":8,"n_estimators":100},
"dataset_version":"D2", "dvc_hash":"9af2…", "git_commit":"a13bc92",
"mlflow_run_id":"78ce…", "metrics":{"f1_macro":0.86}}

Preuves — Pour A et B, capturez la modification, le workflow, le run MLflow, la version enregistrée et les réponses des deux routes avant et après. Utilisez les identifiants complets dans l’API. Expliquez la règle de sélection et la façon de reproduire chaque version.
Observabilite / monitoring
Collectez avec Prometheus le volume, la latence et les erreurs de l’API déployée. Visualisez-les dans Grafana. Définissez une alerte et testez-la. Par exemple, déclenchez une alerte dès cinq entrées rejetées en une minute. Envoyez cinq requêtes invalides, puis laissez la fenêtre s’écouler. Capturez le graphique, l’alerte active et son retour à la normale.
