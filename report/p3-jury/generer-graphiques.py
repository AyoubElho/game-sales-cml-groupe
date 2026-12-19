"""Génère les figures vectorielles à partir du metrics.json d'une exécution."""
from argparse import ArgumentParser
from pathlib import Path
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FuncFormatter


MARINE = "#162C45"
GRIS = "#485567"
BLEU = "#3E6E98"
VERT = "#2C716D"
TRAIT = "#D7DEE6"


def decimal(value, places):
    return f"{value:.{places}f}".replace(".", ",")


def configurer():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": MARINE,
        "axes.labelcolor": MARINE,
        "axes.edgecolor": TRAIT,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": GRIS,
        "ytick.color": GRIS,
        "grid.color": TRAIT,
        "axes.axisbelow": True,
        "pdf.fonttype": 42,
    })


def sauvegarder(fig, dossier, nom):
    fig.savefig(dossier / f"{nom}.pdf", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


def comparer_metriques(lignes, dossier):
    fig, ax = plt.subplots(figsize=(9.5, 2.75), layout="constrained")
    styles = (
        ("accuracy", "Accuracy", MARINE),
        ("precision", "Précision", BLEU),
        ("recall", "Rappel", "#986129"),
        ("f1", "F1", VERT),
    )
    for i, (cle, nom, couleur) in enumerate(styles):
        ax.bar([x + (i - 1.5) * 0.19 for x in range(len(lignes))],
               [ligne[cle] for ligne in lignes], width=0.18, label=nom, color=couleur)
    ax.set_xticks(range(len(lignes)), [ligne["id"] for ligne in lignes],
                  rotation=29, ha="right", fontsize=9)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score moyen")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: decimal(x, 1)))
    ax.grid(axis="y", linewidth=0.6)
    ax.legend(loc="upper right", ncol=4, frameon=False, fontsize=9)
    sauvegarder(fig, dossier, "comparaison-metriques")


def comparer_f1(lignes, gagnant, dossier):
    lignes = sorted(lignes, key=lambda ligne: ligne["f1"], reverse=True)
    fig, ax = plt.subplots(figsize=(9.5, 3.05), layout="constrained")
    for i, ligne in enumerate(lignes):
        identifiant, f1 = ligne["id"], ligne["f1"]
        couleur = MARINE if identifiant == gagnant else TRAIT if identifiant == "baseline" else BLEU
        ax.barh(i, f1, color=couleur, height=0.72)
        ax.text(f1 + 0.006, i, decimal(f1, 3), va="center", fontsize=9)
    ax.set_yticks(range(len(lignes)), [ligne["id"] for ligne in lignes], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 0.40)
    ax.set_xlabel("F1 moyen de la classe positive")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: decimal(x, 2)))
    ax.grid(axis="x", linewidth=0.6)
    sauvegarder(fig, dossier, "comparaison-f1")


def f1_par_periode(candidats, periodes, dossier):
    fig, ax = plt.subplots(figsize=(9.2, 3.9), layout="constrained")
    for i, ((debut, fin), couleur, symbole) in enumerate(zip(
        periodes, (BLEU, "#986129", VERT), ("o", "s", "^"), strict=True
    )):
        ax.scatter([c["folds"][i]["f1"] for c in candidats], range(len(candidats)),
                   marker=symbole, s=45, color=couleur, label=f"{debut}–{fin}")
    ax.set_yticks(range(len(candidats)), [c["id"] for c in candidats])
    ax.invert_yaxis()
    ax.set_xlabel("F1 de la classe positive")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: decimal(x, 2)))
    ax.grid(linewidth=0.6)
    ax.legend(ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1), frameon=False)
    sauvegarder(fig, dossier, "f1-par-periode")


def matrice_confusion(matrice, dossier):
    fig, ax = plt.subplots(figsize=(4.0, 3.1), layout="constrained")
    couleurs = ((MARINE, "#D6E2EE"), ("#E6EBF1", "#D6E2EE"))
    for ligne, valeurs in enumerate(matrice):
        for colonne, nombre in enumerate(valeurs):
            ax.add_patch(Rectangle((colonne, 1 - ligne), 1, 1, color=couleurs[ligne][colonne]))
            ax.text(colonne + 0.5, 1.5 - ligne, f"{nombre:,}".replace(",", " "),
                    ha="center", va="center", fontsize=15, weight="bold",
                    color="white" if ligne == colonne == 0 else MARINE)
    ax.set(xlim=(0, 2), ylim=(0, 2), aspect="equal",
           xlabel="Classe prédite", ylabel="Classe réelle")
    ax.set_xticks((0.5, 1.5), ("Sous le seuil", "Seuil atteint"))
    ax.set_yticks((1.5, 0.5), ("Sous le seuil", "Seuil atteint"))
    ax.tick_params(length=0)
    sauvegarder(fig, dossier, "matrice-confusion")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("metrics", type=Path)
    parser.add_argument("metadata", type=Path)
    args = parser.parse_args()
    mesures = json.loads(args.metrics.read_text())
    trace = json.loads(args.metadata.read_text())
    dossier = Path(__file__).resolve().parent / "figures"
    dossier.mkdir(exist_ok=True)
    configurer()
    comparer_metriques(mesures["validation_comparison"], dossier)
    comparer_f1(mesures["validation_comparison"], mesures["winner"]["id"], dossier)
    f1_par_periode(mesures["candidates"], trace["validation_windows"], dossier)
    matrice_confusion(mesures["holdout"]["confusion_matrix"], dossier)
