import os
from flask import Flask, render_template, request, send_file
from werkzeug.utils import secure_filename

app = Flask(__name__)

DOSSIER_TELEVERSEMENT = "Televersements"
DOSSIER_RAPPORTS = "Rapports"
EXTENSIONS_AUTORISEES = {"log", "txt"}

app.config["UPLOAD_FOLDER"] = DOSSIER_TELEVERSEMENT
app.config["REPORT_FOLDER"] = DOSSIER_RAPPORTS

os.makedirs(DOSSIER_TELEVERSEMENT, exist_ok=True)
os.makedirs(DOSSIER_RAPPORTS, exist_ok=True)


def fichier_autorise(nom_fichier):
    return "." in nom_fichier and nom_fichier.rsplit(".", 1)[1].lower() in EXTENSIONS_AUTORISEES


def analyser_fichier_journal(chemin_fichier):
    nombre_erreurs = 0
    nombre_avertissements = 0
    nombre_informations = 0
    lignes_critiques = []
    toutes_les_lignes = []

    with open(chemin_fichier, "r", encoding="utf-8", errors="ignore") as fichier:
        for ligne in fichier:
            ligne_propre = ligne.strip()

            if not ligne_propre:
                continue

            toutes_les_lignes.append(ligne_propre)

            if "ERROR" in ligne_propre:
                nombre_erreurs += 1
                lignes_critiques.append(ligne_propre)

            elif "WARNING" in ligne_propre:
                nombre_avertissements += 1
                lignes_critiques.append(ligne_propre)

            elif "INFO" in ligne_propre:
                nombre_informations += 1

    return {
        "nombre_erreurs": nombre_erreurs,
        "nombre_avertissements": nombre_avertissements,
        "nombre_informations": nombre_informations,
        "lignes_critiques": lignes_critiques,
        "toutes_les_lignes": toutes_les_lignes
    }


def generer_rapport_complet(nom_fichier, resultats):
    contenu = "RAPPORT COMPLET D'ANALYSE\n"
    contenu += "=============================\n\n"
    contenu += f"Fichier analysé : {nom_fichier}\n\n"
    contenu += f"Nombre d'erreurs : {resultats['nombre_erreurs']}\n"
    contenu += f"Nombre d'avertissements : {resultats['nombre_avertissements']}\n"
    contenu += f"Nombre d'informations : {resultats['nombre_informations']}\n\n"
    contenu += "Lignes critiques :\n"
    contenu += "-------------------------\n"

    if resultats["lignes_critiques"]:
        for ligne in resultats["lignes_critiques"]:
            contenu += f"{ligne}\n"
    else:
        contenu += "Aucune ligne critique détectée.\n"

    return contenu


def rechercher_par_mot_cle(toutes_les_lignes, mot_cle):
    mot_cle_normalise = mot_cle.lower().strip()

    lignes_trouvees = [
        ligne for ligne in toutes_les_lignes
        if mot_cle_normalise in ligne.lower()
    ]

    nb_erreurs = 0
    nb_avertissements = 0
    nb_informations = 0
    nb_autres = 0

    for ligne in lignes_trouvees:
        if "ERROR" in ligne:
            nb_erreurs += 1
        elif "WARNING" in ligne:
            nb_avertissements += 1
        elif "INFO" in ligne:
            nb_informations += 1
        else:
            nb_autres += 1

    return {
        "mot_cle": mot_cle,
        "nombre_resultats": len(lignes_trouvees),
        "nombre_erreurs": nb_erreurs,
        "nombre_avertissements": nb_avertissements,
        "nombre_informations": nb_informations,
        "nombre_autres": nb_autres,
        "lignes_trouvees": lignes_trouvees
    }


def generer_rapport_recherche(nom_fichier, donnees_recherche):
    contenu = "RAPPORT FILTRÉ PAR RECHERCHE\n"
    contenu += "================================\n\n"
    contenu += f"Fichier analysé : {nom_fichier}\n"
    contenu += f"Mot-clé recherché : {donnees_recherche['mot_cle']}\n\n"
    contenu += f"Nombre de lignes trouvées : {donnees_recherche['nombre_resultats']}\n"
    contenu += f"Erreurs : {donnees_recherche['nombre_erreurs']}\n"
    contenu += f"Avertissements : {donnees_recherche['nombre_avertissements']}\n"
    contenu += f"Informations : {donnees_recherche['nombre_informations']}\n"
    contenu += f"Autres : {donnees_recherche['nombre_autres']}\n\n"
    contenu += "Lignes trouvées :\n"
    contenu += "-------------------------\n"

    if donnees_recherche["lignes_trouvees"]:
        for ligne in donnees_recherche["lignes_trouvees"]:
            contenu += f"{ligne}\n"
    else:
        contenu += "Aucune ligne ne correspond au mot-clé recherché.\n"

    return contenu


@app.route("/", methods=["GET", "POST"])
def accueil():
    if request.method == "POST":
        if "fichier_journal" not in request.files:
            return render_template("index.html", erreur="Aucun fichier sélectionné.")

        fichier = request.files["fichier_journal"]

        if fichier.filename == "":
            return render_template("index.html", erreur="Veuillez choisir un fichier.")

        if fichier and fichier_autorise(fichier.filename):
            nom_fichier = secure_filename(fichier.filename)
            chemin_fichier = os.path.join(app.config["UPLOAD_FOLDER"], nom_fichier)
            fichier.save(chemin_fichier)

            resultats = analyser_fichier_journal(chemin_fichier)

            nom_rapport_complet = f"rapport_complet_{nom_fichier}.txt"
            chemin_rapport_complet = os.path.join(app.config["REPORT_FOLDER"], nom_rapport_complet)

            with open(chemin_rapport_complet, "w", encoding="utf-8") as rapport:
                rapport.write(generer_rapport_complet(nom_fichier, resultats))

            return render_template(
                "resultat.html",
                nom_fichier=nom_fichier,
                chemin_fichier=chemin_fichier,
                nombre_erreurs=resultats["nombre_erreurs"],
                nombre_avertissements=resultats["nombre_avertissements"],
                nombre_informations=resultats["nombre_informations"],
                lignes_critiques=resultats["lignes_critiques"],
                nom_rapport_complet=nom_rapport_complet,
                mode_recherche=False
            )

        return render_template("index.html", erreur="Format non autorisé (.log ou .txt uniquement)")

    return render_template("index.html")


@app.route("/rechercher", methods=["POST"])
def rechercher():
    nom_fichier = request.form.get("nom_fichier", "").strip()
    mot_cle = request.form.get("mot_cle", "").strip()

    if not nom_fichier:
        return render_template("index.html", erreur="Fichier introuvable pour la recherche.")

    chemin_fichier = os.path.join(app.config["UPLOAD_FOLDER"], nom_fichier)

    if not os.path.exists(chemin_fichier):
        return render_template("index.html", erreur="Le fichier analysé n'existe plus.")

    resultats = analyser_fichier_journal(chemin_fichier)

    nom_rapport_complet = f"rapport_complet_{nom_fichier}.txt"
    chemin_rapport_complet = os.path.join(app.config["REPORT_FOLDER"], nom_rapport_complet)

    if not os.path.exists(chemin_rapport_complet):
        with open(chemin_rapport_complet, "w", encoding="utf-8") as rapport:
            rapport.write(generer_rapport_complet(nom_fichier, resultats))

    if not mot_cle:
        return render_template(
            "resultat.html",
            nom_fichier=nom_fichier,
            chemin_fichier=chemin_fichier,
            nombre_erreurs=resultats["nombre_erreurs"],
            nombre_avertissements=resultats["nombre_avertissements"],
            nombre_informations=resultats["nombre_informations"],
            lignes_critiques=resultats["lignes_critiques"],
            nom_rapport_complet=nom_rapport_complet,
            mode_recherche=False
        )

    donnees_recherche = rechercher_par_mot_cle(resultats["toutes_les_lignes"], mot_cle)

    nom_rapport_recherche = f"rapport_recherche_{mot_cle}_{nom_fichier}.txt"
    nom_rapport_recherche = secure_filename(nom_rapport_recherche)
    chemin_rapport_recherche = os.path.join(app.config["REPORT_FOLDER"], nom_rapport_recherche)

    with open(chemin_rapport_recherche, "w", encoding="utf-8") as rapport:
        rapport.write(generer_rapport_recherche(nom_fichier, donnees_recherche))

    return render_template(
        "resultat.html",
        nom_fichier=nom_fichier,
        chemin_fichier=chemin_fichier,
        nombre_erreurs=resultats["nombre_erreurs"],
        nombre_avertissements=resultats["nombre_avertissements"],
        nombre_informations=resultats["nombre_informations"],
        lignes_critiques=resultats["lignes_critiques"],
        nom_rapport_complet=nom_rapport_complet,
        mode_recherche=True,
        mot_cle=donnees_recherche["mot_cle"],
        nombre_resultats_recherche=donnees_recherche["nombre_resultats"],
        nombre_erreurs_recherche=donnees_recherche["nombre_erreurs"],
        nombre_avertissements_recherche=donnees_recherche["nombre_avertissements"],
        nombre_informations_recherche=donnees_recherche["nombre_informations"],
        nombre_autres_recherche=donnees_recherche["nombre_autres"],
        lignes_recherche=donnees_recherche["lignes_trouvees"],
        nom_rapport_recherche=nom_rapport_recherche
    )


@app.route("/telecharger-rapport/<nom_rapport>")
def telecharger_rapport(nom_rapport):
    chemin_rapport = os.path.join(app.config["REPORT_FOLDER"], nom_rapport)
    return send_file(chemin_rapport, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)