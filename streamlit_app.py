
!pip -q install gradio pandas

import sqlite3
import pandas as pd
import gradio as gr
from datetime import date

# 1. Création de la base de données
DB = "homecare_colab.db"

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nom TEXT NOT NULL,
            prenom TEXT NOT NULL,
            age INTEGER,
            telephone TEXT,
            adresse TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS visites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER,
            date_visite TEXT,
            soins TEXT,
            observations TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# 2. Afficher les patients
def afficher_patients(recherche=""):
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT id, nom, prenom, age, telephone, adresse
        FROM patients
        WHERE nom LIKE ? OR prenom LIKE ?
        ORDER BY nom
    """, conn, params=(f"%{recherche}%", f"%{recherche}%"))
    conn.close()
    return df

# 3. Ajouter un patient
def ajouter_patient(nom, prenom, age, telephone, adresse):
    if not nom or not prenom:
        return "Veuillez saisir le nom et le prénom.", afficher_patients(), gr.Dropdown(choices=[])

    if age is not None and (age < 0 or age > 120 or int(age) != age):
        return "Veuillez saisir un âge valide.", afficher_patients(), gr.Dropdown(choices=[])

    conn = sqlite3.connect(DB)
    conn.execute("""
        INSERT INTO patients (nom, prenom, age, telephone, adresse)
        VALUES (?, ?, ?, ?, ?)
    """, (nom.strip(), prenom.strip(), int(age) if age is not None else None,
          telephone, adresse))
    conn.commit()
    conn.close()

    return (
        "Patient ajouté avec succès !",
        afficher_patients(),
        liste_patients()
    )

# 4. Liste des patients pour sélectionner un dossier
def liste_patients():
    conn = sqlite3.connect(DB)
    rows = conn.execute(
        "SELECT id, nom, prenom FROM patients ORDER BY nom"
    ).fetchall()
    conn.close()

    choices = [
        (f"{nom} {prenom} (N° {pid})", pid)
        for pid, nom, prenom in rows
    ]
    return gr.Dropdown(choices=choices, value=None)

# 5. Enregistrer une visite
def ajouter_visite(patient_id, date_visite, soins, observations):
    if patient_id is None:
        return "Sélectionnez un patient."

    if not soins or not soins.strip():
        return "Veuillez décrire les soins ou activités réalisés."

    try:
        date.fromisoformat(date_visite)
    except (ValueError, TypeError):
        return "Date invalide. Utilisez le format AAAA-MM-JJ."

    conn = sqlite3.connect(DB)
    conn.execute("""
        INSERT INTO visites
        (patient_id, date_visite, soins, observations)
        VALUES (?, ?, ?, ?)
    """, (int(patient_id), date_visite, soins, observations))
    conn.commit()
    conn.close()

    return "Visite enregistrée avec succès !"

# 6. Consulter l'historique
def historique(patient_id):
    if patient_id is None:
        return pd.DataFrame(columns=[
            "Date", "Soins réalisés", "Observations"
        ])

    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT date_visite AS 'Date',
               soins AS 'Soins réalisés',
               observations AS 'Observations'
        FROM visites
        WHERE patient_id = ?
        ORDER BY date_visite DESC
    """, conn, params=(int(patient_id),))
    conn.close()
    return df

# 7. Création de l'interface
with gr.Blocks(title="HomeCare - Suivi à domicile") as app:

    gr.Markdown("""
    # 🏠 HomeCare
    ### Application de suivi des patients à domicile

    Gérez les dossiers des patients et enregistrez leurs visites.
    """)

    with gr.Tab("👤 Gestion des patients"):

        gr.Markdown("### Ajouter un nouveau patient")

        with gr.Row():
            nom = gr.Textbox(label="Nom")
            prenom = gr.Textbox(label="Prénom")

        with gr.Row():
            age = gr.Number(label="Âge", precision=0)
            telephone = gr.Textbox(label="Téléphone")

        adresse = gr.Textbox(label="Adresse")

        btn_ajouter = gr.Button("➕ Ajouter le patient", variant="primary")
        resultat_patient = gr.Textbox(label="Résultat")

        gr.Markdown("### Liste des patients")

        recherche = gr.Textbox(label="Rechercher par nom ou prénom")
        tableau_patients = gr.Dataframe(
            value=afficher_patients(),
            label="Patients enregistrés",
            interactive=False
        )

        btn_rechercher = gr.Button("🔍 Rechercher")
        btn_tous = gr.Button("Afficher tous les patients")

        btn_ajouter.click(
            ajouter_patient,
            inputs=[nom, prenom, age, telephone, adresse],
            outputs=[resultat_patient, tableau_patients, patient_select]
        )

        btn_rechercher.click(
            afficher_patients,
            inputs=recherche,
            outputs=tableau_patients
        )

        btn_tous.click(
            lambda: afficher_patients(""),
            outputs=tableau_patients
        )

    with gr.Tab("🏥 Visites à domicile"):

        gr.Markdown("### Enregistrer une visite")

        patient_select = gr.Dropdown(
            label="Sélectionner un patient",
            choices=[],
            interactive=True
        )

        btn_actualiser = gr.Button("Actualiser la liste des patients")
        btn_actualiser.click(
            liste_patients,
            outputs=patient_select
        )

        date_visite = gr.Textbox(
            label="Date de la visite (AAAA-MM-JJ)",
            value=date.today().isoformat()
        )

        soins = gr.Textbox(
            label="Soins ou activités réalisés",
            lines=3,
            placeholder="Décrire les activités effectuées..."
        )

        observations = gr.Textbox(
            label="Observations et évolution du patient",
            lines=3,
            placeholder="Noter les observations..."
        )

        btn_visite = gr.Button("💾 Enregistrer la visite", variant="primary")
        resultat_visite = gr.Textbox(label="Résultat")

        btn_visite.click(
            ajouter_visite,
            inputs=[patient_select, date_visite, soins, observations],
            outputs=resultat_visite
        )

        gr.Markdown("### Historique des visites")

        btn_historique = gr.Button("Afficher l'historique")
        tableau_historique = gr.Dataframe(
            label="Historique du patient",
            interactive=False
        )

        btn_historique.click(
            historique,
            inputs=patient_select,
            outputs=tableau_historique
        )

    gr.Markdown("""
    ---
    **HomeCare | Projet universitaire de prototypage**

    Version de démonstration destinée à tester la gestion des patients
    et le suivi des visites à domicile.
    """)

# 8. Lancement
app.launch(share=True)
