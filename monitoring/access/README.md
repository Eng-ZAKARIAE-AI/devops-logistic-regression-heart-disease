# Accès local au tableau de bord Azure

L'adresse http://127.0.0.1:3300/d/heart/heart-api utilise un client Nginx local avec un certificat TLS valable 30 jours. Docker Desktop doit fonctionner. Le relais de lecture Grafana utilise une route Traefik TCP avec SNI sur le point d'entrée web. Les requêtes HTTP habituelles continuent vers Flask. Les ports 3000 et 9090 restent internes.

Pour provisionner depuis la racine du dépôt, exécuter `python monitoring/access/create_client.py` avec cryptography installé. Seul le certificat public client-ca.crt encodé en base64 est fourni au workflow Grafana viewer access sur main. Le certificat de serveur PUBLIC_SERVER_CERT, décodé depuis le résultat de cette exécution GitHub authentifiée, doit être placé dans artifacts/grafana-local/server.crt. Ne jamais publier client.key. Le fichier local.conf contient l'adresse de la VM.

Lancer le conteneur local uniquement sur 127.0.0.1:3300, avec le répertoire artifacts/grafana-local monté en lecture seule dans /etc/heart et local.conf dans /etc/nginx/conf.d/default.conf. Les autres utilisateurs ou logiciels de ce poste peuvent accéder au tableau de bord pendant son fonctionnement.

Arrêt local avec `docker stop heart-grafana-local`, reprise avec `docker start heart-grafana-local`. Pour révoquer le certificat client, remplacer l'autorité publique avec le même workflow puis vérifier la fin du déploiement. Pour fermer l'accès distant depuis un contexte administrateur du cluster, supprimer la route avec `kubectl -n default delete ingressroutetcp heart-viewer`. Le service Grafana interne reste accessible dans le cluster.
