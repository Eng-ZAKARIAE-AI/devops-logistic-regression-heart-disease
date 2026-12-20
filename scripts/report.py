from pathlib import Path
from playwright.sync_api import sync_playwright
import os

root = Path.cwd().as_uri()
html = f"""<!doctype html><meta charset="utf-8">
<style>
@page{{size:A4;margin:17mm}}
body{{font:16px/1.5 Segoe UI,sans-serif;color:#14334c;margin:0}}
h1{{font-size:32px;line-height:1.2}}h2,b{{color:#007465}}h2{{font-size:20px}}
img{{width:100%}}section{{break-before:page}}
header{{font-weight:bold;color:#235bbc;letter-spacing:2px}}
aside{{padding:15px;background:#eaf5f2}}code{{font-size:14px}}
</style>
<header>01 / DEVOPS & MLOPS · RAPPORT DE PROJET</header>
<h1>Prédire une classe sur les données Cleveland</h1>
<p>Un étudiant modifie 13 variables numériques et observe le score de la classe 1. La page utilise un exemple fictif. La décision au seuil de 0,5 illustre la classification binaire et ne constitue pas un diagnostic.</p>
<img src="{root}/docs/architecture.svg">
<h2>Du fichier au modèle</h2>
<p>Les 303 observations de <a href="https://archive.ics.uci.edu/dataset/45/heart+disease">UCI Heart Disease</a> sont réparties en 242 exemples d’entraînement et 61 de test, avec stratification et graine 42. Les médianes et le StandardScaler sont ajustés sur les 242 exemples. La régression logistique NumPy apprend pendant 2 000 itérations au pas 0,1.</p>
<aside><b>D1 · C1</b> — F1 macro observé de 0,869 pour un seuil de promotion de 0,75. Ce résultat sur un seul découpage ne prouve pas la généralisation clinique. Voir src/train.py et training.json.</aside>
<section><header>02 / VÉRIFICATION LOCALE</header>
<h1>Une erreur suivie d’une prédiction</h1>
<p>Page testée sur http://127.0.0.1:5071/ avec scripts/browser_test.py. Après un premier succès, vider age doit produire HTTP 400. Le navigateur affiche le champ à corriger.</p>
<img src="{root}/screenshots/error.png" style="width:87%">
<p>Rétablir 55 et cliquer sur Prédire doit rendre HTTP 200. La classe, le score et le début de la version réapparaissent. Entrée complète dans example.json.</p>
<img src="{root}/screenshots/recovery.png" style="width:87%"></section>
<section><header>03 / LIVRAISON ET LIMITES</header>
<h1>Vérifier la version livrée</h1>
<h2>Contrat local</h2>
<p>Le test Docker local a réussi (200, 400, 200). Le script scripts/smoke.py interroge /health et /model-card puis appelle /predict trois fois. Il vérifie les statuts 200, 400 puis 200 et l’identité de version entre les routes. L’API charge une fois les poids, le biais, la normalisation et la fiche au démarrage.</p>
<aside>MEASURES</aside>
<h2>Déploiement prévu</h2>
<p>Après les tests et SonarQube Cloud, le workflow .github/workflows/ci.yml doit tester le conteneur puis publier son empreinte sur GHCR. K3s déploie deux réplicas sur une seule VM Azure B2als_v2. Cette architecture limite les ressources et reste vulnérable à une panne de la VM.</p>
<p>Hypothèse de budget pour 24 h, hors trafic et crédits, sur une VM avec 32 Gio. Avec des tarifs fictifs de 0,06 USD/h pour la VM, 0,005 USD/h pour IPv4 et 0,10 USD/Gio/mois, le total est d’environ 1,67 USD. Vérifier les coûts réels dans Azure.</p>
<h2>Preuves à joindre après exécution distante</h2>
<p>Le lien GitHub reste à renseigner. Joindre les liens des PR et des exécutions, les seuils et refus Sonar, les captures Terraform, les empreintes GHCR et pod, le remplacement d’un pod et le retour arrière. Tester depuis une seconde machine avec des données fictives.</p>
<p>Pour les bonus, capturer les expériences D2/C1 et D2/C2, un refus, les versions servies et l’alerte Grafana avant et après cinq rejets. Le README décrit les commandes. Ces opérations ne sont pas attestées par les captures locales.</p></section><section><header>04 / INFRASTRUCTURE AZURE</header>
<h1>Un cluster K3s prêt pour le déploiement</h1>
<p>Les observations suivantes proviennent des sorties PowerShell fournies depuis Azure Cloud Shell. Les identifiants d’abonnement ont été omis.</p>
<h2>1. Créer les ressources avec Terraform</h2>
<p>Le plan devait isoler le projet dans rg-heart-demo sans modifier les ressources existantes. Le bilan de création correspond aux huit ajouts annoncés.</p>
<aside><code>Plan: 8 to add, 0 to change, 0 to destroy.<br>Apply complete! Resources: 8 added, 0 changed, 0 destroyed.</code></aside>
<h2>2. Relancer terraform plan</h2>
<p>Le second plan devait être vide. Terraform confirme la concordance entre les ressources gérées et le fichier infra/main.tf.</p>
<aside><code>No changes. Your infrastructure matches the configuration.</code></aside>
<h2>3. Contrôler le nœud et les services</h2>
<p>Azure Run Command a exécuté kubectl get nodes et kubectl get pods -A. Le nœud est prêt et les services réseau répondent aux contrôles de disponibilité.</p>
<aside><code>heart-k3s &nbsp; Ready &nbsp; control-plane &nbsp; v1.37.4+k3s1</code><br>CoreDNS, Traefik et metrics-server sont Running (1/1). Les tâches Helm sont terminées (Completed).</aside>
<p>Adresse prévue pour la démonstration <b>http://4.221.177.18</b>. Seuls les composants système apparaissent dans la sortie. Le service de prédiction reste à déployer et à tester depuis une autre machine.</p>
<p>Joindre les captures originales du terminal avant la remise.</p></section>"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("CHANNEL"))
    page = browser.new_page()
    page.goto(root + "/api/templates/index.html")
    page.set_content(html.replace("MEASURES", "20 tests réussis, couverture de 87 % avec entraînement inclus. Sur Windows, un essai a duré 0,53 s hors imports. Sur 100 appels Flask en mémoire, moyenne de 2,94 ms et mémoire résidente du processus de 150 Mio après la série."))
    page.pdf(path="docs/rapport.pdf", prefer_css_page_size=True, print_background=True)
    browser.close()


