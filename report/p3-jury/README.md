# Projet P3 — Rapport pour le jury

Dans Overleaf, importer l’archive ZIP comme projet, sélectionner main.tex
et compiler avec pdfLaTeX. Les chapitres se trouvent dans le dossier chapitres.
Les champs de la page de garde sont déclarés au début de main.tex.

Les onze captures du rapport initial sont conservées dans le dossier figures.
Le rognage de présentation est défini dans LaTeX et les originaux restent
disponibles. Les quatre graphiques sont fournis en PDF vectoriel. Pour les
recalculer à partir d’une exécution, lancer avec Python et Matplotlib :

~~~bash
python generer-graphiques.py /chemin/vers/metrics.json /chemin/vers/run_metadata.json
~~~

## À compléter avant la remise

1. Ajouter la preuve d’une relance depuis un clone sur une autre machine et
   renseigner la fiche de reproductibilité de l’annexe B.
2. Les captures de la PR n° 4 ne montrent pas d’approbation de revue.
   Si une revue de code a eu lieu, joindre une preuve.
3. Valider le dvc pull direct depuis Google Drive puis intégrer la branche DVC
   dans main. Le téléchargement manuel et l’empreinte ont été vérifiés.
4. Vérifier que l’enseignant a accès au dépôt GitHub privé.

Le PDF de remise du binôme Ayoub El Houani et Oussama Felouach (SDIA,
2026–2027) est **DEVOPS2026_P3_ElHouani-Felouach_rapport.pdf**.

## Changements par rapport à la version précédente

Le rapport est organisé en cinq chapitres, précédés d’un résumé bilingue et
de listes navigables. Les six schémas décrivent les flux réellement mis en
œuvre. Les captures sont légendées dans les sections qu’elles documentent.
Les quatre graphiques vectoriels sont reconstruits à partir des métriques
enregistrées et accompagnés d’une lecture des scores et des erreurs.
Les références sont conservées. Les preuves disponibles et les vérifications
restant à faire sont recensées en annexe.
