# Analyseur de journaux IT (Flask)

Application web développée en Python permettant d’analyser des fichiers journaux (.log, .txt), détecter les anomalies et générer des rapports exploitables.

---

## Fonctionnalités

- Téléversement de fichiers journaux (.log, .txt)
- Analyse des événements : ERROR, WARNING, INFO
- Affichage des lignes critiques
- Recherche par mot-clé dans l’ensemble du fichier
- Visualisation simultanée :
  - Vue globale (lignes critiques)
  - Vue filtrée (résultats de recherche)
- Génération de rapports téléchargeables :
  - Rapport complet
  - Rapport filtré

---

## Technologies utilisées

- Python
- Flask
- HTML / CSS
- Bootstrap

---

## Installation

1. Cloner le projet :

```bash
git clone https://github.com/darinfengyep/analyseur-logs.git
cd analyseur-logs