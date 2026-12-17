# Démonstration P3

1. Ouvrir le dépôt GitHub et présenter les branches et les PR.
2. Présenter le Dockerfile, le manifeste et les deux workflows.
3. Montrer le pointeur DVC et le stockage Drive.
4. Avec une autorisation personnelle, lancer `dvc pull -r drive` et vérifier le SHA-256 avec `sha256sum data/vgsales.csv`.
5. Lancer `make reproduce` avec Docker démarré et Internet disponible pour le build.
6. Montrer les 12 tests dans le terminal.
7. Présenter les candidats, les fenêtres chronologiques et le F1.
8. Ouvrir Actions et consulter les étapes de la CI.
9. Ouvrir la PR n° 2 et son commentaire CML.
10. Comparer les résultats et présenter la revue et la fusion de la PR n° 5.

## Secours hors ligne

Si le réseau est indisponible, présenter les captures du rapport et les
fichiers de résultats conservés dans les journaux de démonstration.
Une image Docker déjà construite permet `make test` et `make experiment`.
Ces commandes nécessitent que l'image locale existe. Les captures et
journaux sont des preuves d'exécutions passées.
