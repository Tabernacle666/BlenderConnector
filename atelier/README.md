# Atelier ASSETS OASIS

Branche dédiée `team/assets` du dépôt BlenderConnector. Toutes les catégories
utilisent le même protocole, sans modifier le dépôt moteur. Chaque script porte
un identifiant unique (nouvelle révision = nouveau nom).

Depuis CMD, une fois la branche sélectionnée :

    pull_build_capture.bat
    git push

Le premier appel fait un pull fast-forward, exécute l'unique script en attente
(ou le nom explicitement fourni), enregistre le .blend dans outputs/atelier,
rend des JPG et prépare un commit local dont le message est le nom du script.
Il ouvre ensuite le .blend si le build réussit. Aucun push automatique.
Si plusieurs scripts sont en attente, choisir par nom :

    pull_build_capture.bat 000-probe
    git push

Les scripts se trouvent dans atelier/scripts. Contrat Python :
`build(output_dir)` crée la scène à partir d'une scène vide. `FRAME` optionnel
sélectionne une pose, `VIEWS` les vues de contrôle. Le script peut exporter
ses propres GLB, rig JSON, JPG ou autres livrables dans output_dir. Les gros
fichiers restent locaux. Le runner écrit un rapport et sauvegarde le .blend.
Les JPG <2 Mo et report.json sont copiés dans feedback/atelier/<id>.

Un échec est également commité comme rapport, avec le log détaillé local.
Les scripts ne sont pas automatiquement relancés; utiliser un nouvel ID.
Aucune livraison ou intégration OASIS n'est présumée. Le probe est seulement
un test de circulation des commandes et des images.

Sécurité : Python bpy est du code natif exécuté avec les droits de l'utilisateur
Windows, pas un bac à sable. Ne lancer que des scripts d'auteurs de confiance.
Le lancement manuel est l'autorisation d'exécution; ne pas utiliser Watch.bat
sur cette branche. Le watcher historique de main reste inchangé.

Le build initial est en arrière-plan, puis le modèle est ouvert dans Blender.
Le mode d'usinage progressif dans une fenêtre déjà ouverte est un chantier
distinct. Les tests Windows et les captures effectives restent à effectuer.
