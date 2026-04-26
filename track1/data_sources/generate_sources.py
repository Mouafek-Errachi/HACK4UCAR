"""
generate_sources.py
Creates realistic sample source files for the ingestion pipeline:
  pdfs/   → grades_2024_S1.pdf, budget_2024.pdf
  excel/  → staff_list.xlsx, enrollment_2024.xlsx, research_data.xlsx
  images/ → attendance_sheet.png
"""
import os, random, string
from pathlib import Path
from datetime import date, timedelta

from faker import Faker
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import openpyxl
from PIL import Image, ImageDraw, ImageFont

fake = Faker("fr_FR")
random.seed(42)

BASE = Path(__file__).parent
(BASE / "pdfs").mkdir(exist_ok=True)
(BASE / "excel").mkdir(exist_ok=True)
(BASE / "images").mkdir(exist_ok=True)

# ── Seed entities ──────────────────────────────────────────────────────────────
FACULTY = "Faculté des Sciences et Technologies de Tunis"
DEPARTMENTS = ["Informatique", "Mathématiques", "Physique", "Chimie", "Génie Civil"]
PROGRAMS = [
    ("LF Informatique", "Licence", 3),
    ("Master IA", "Master", 2),
    ("LF Mathématiques", "Licence", 3),
    ("LF Physique", "Licence", 3),
    ("Génie Logiciel", "Ingénieur", 5),
    ("Réseaux & Télécoms", "Ingénieur", 5),
    ("Master Analyse", "Master", 2),
    ("LF Chimie", "Licence", 3),
]
COURSES = [
    ("INFO101","Algorithmique","Informatique",1),
    ("INFO102","Bases de données","Informatique",1),
    ("INFO201","Systèmes d'exploitation","Informatique",2),
    ("INFO202","Réseaux informatiques","Informatique",2),
    ("MATH101","Analyse 1","Mathématiques",1),
    ("MATH102","Algèbre linéaire","Mathématiques",1),
    ("PHYS101","Mécanique","Physique",1),
    ("CHIM101","Chimie générale","Chimie",1),
]
TUNISIAN_NAMES = [
    "Ahmed Ben Ali","Fatma Karray","Mohamed Trabelsi","Amira Chaari","Yassine Maamouri",
    "Nour Belhaj","Rami Oueslati","Sonia Mansouri","Karim Bouazizi","Leila Dridi",
    "Houssem Gharbi","Ines Zouari","Maher Sfaxi","Rim Hamdi","Tarek Jebali",
    "Salma Ayari","Fares Elloumi","Nesrine Abidi","Bilel Chaker","Mariam Sassi",
    "Omar Boughanmi","Hana Chebbi","Mehdi Arfaoui","Syrine Khediri","Anis Touati",
    "Dorra Saadaoui","Skander Hadj","Rania Ferchichi","Wassim Turki","Ameni Hajri",
    "Chiheb Mejri","Mouna Tlili","Zied Nasri","Sara Braham","Khalil Mzoughi",
    "Asma Guesmi","Aymen Hamdani","Olfa Rekik","Hamza Ben Slimane","Nadia Kammoun",
    "Issam Khemiri","Ghofrane Saidani","Lamine Kouki","Maroua Achour","Sami Zribi",
    "Emna Belguith","Youssef Baccouche","Dalel Souissi","Ramzi Bel Hadj","Alia Haj Amor",
]
STAFF_ROLES = ["teaching"]*30 + ["administrative"]*12 + ["research"]*5 + ["technical"]*3
STAFF_CONTRACTS = ["permanent"]*25 + ["fixed_term"]*15 + ["part_time"]*10
STAFF_NAMES = [
    "Pr. Mounir Zrigui","Pr. Hedia Maraoui","Dr. Slim Mesfar","Dr. Ines Zouaghi",
    "Pr. Adel Ghouila","Dr. Yassine Ayadi","Pr. Sihem Ben Sassi","Dr. Kamel Smaili",
    "Pr. Lamia Hadrich","Dr. Mohamed Bécha","Mme. Fatma Omri","M. Tahar Ben Hamida",
    "Dr. Rym Khediri","Pr. Noureddine Ellouze","Dr. Sana Jamoussi","M. Ali Mhiri",
    "Pr. Chokri Ben Amar","Dr. Hela Boujelbene","M. Faouzi Harrabi","Mme. Radhia Skhiri",
    "Dr. Maher Khemakhem","Pr. Adnane Benali","Mme. Khadija Louati","M. Hassen Mrabet",
    "Dr. Raouf Hamzaoui","Pr. Wafa Barhoumi","M. Nabil Jerbi","Mme. Saoussen Marrakchi",
    "Dr. Tarek Hamrouni","Pr. Salma Jabeur","M. Zouhair Lachiri","Dr. Olfa Nasraoui",
    "Mme. Asma Gueddana","M. Fathi Ghorbel","Dr. Amel Borgi","Pr. Khaled Bsaies",
    "Mme. Lobna Romdhane","M. Chiheb Trabelsi","Dr. Raja Rezgui","Pr. Mounira Kteich",
    "M. Nizar Khlif","Mme. Hajer Baazaoui","Dr. Amor Koubaa","M. Bilel Gargouri",
    "Mme. Sirine Chaieb","Dr. Faïçal Maâlej","M. Wissem Chebbi","Pr. Donia Bouamor",
    "Mme. Amira Feki","M. Skander Ben Mansour",
]

def rnd_score():
    return round(random.uniform(6.0, 20.0), 2)

def make_pdf_grades(path: Path):
    doc = SimpleDocTemplate(str(path), pagesize=A4)
    styles = getSampleStyleSheet()
    story = []
    story.append(Paragraph(f"<b>{FACULTY}</b>", styles["Title"]))
    story.append(Paragraph("Relevé de Notes — Semestre 1 — 2024-2025", styles["Heading2"]))
    story.append(Spacer(1, 12))
    header = ["Matricule","Nom Complet","Programme","Code Matière","Matière","Note DS","Note Exam","Note CC","Mention"]
    rows = [header]
    for i, name in enumerate(TUNISIAN_NAMES[:40]):
        prog = random.choice(PROGRAMS)[0]
        course = random.choice(COURSES)
        ds = rnd_score(); exam = rnd_score(); cc = rnd_score()
        overall = round(exam*0.6 + ds*0.2 + cc*0.2, 2)
        mention = "Admis" if overall >= 10 else "Ajourné"
        rows.append([
            f"ETU{i+1:03d}", name, prog, course[0], course[1],
            str(ds), str(exam), str(cc), mention
        ])
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#4f46e5")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTSIZE",   (0,0), (-1,0), 8),
        ("FONTSIZE",   (0,1), (-1,-1), 7),
        ("GRID",       (0,0), (-1,-1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f8f8ff")]),
        ("ALIGN",      (5,0), (-1,-1), "CENTER"),
    ]))
    story.append(t)
    doc.build(story)
    print(f"  ✓ {path.name}")

def make_pdf_budget(path: Path):
    doc = SimpleDocTemplate(str(path), pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"<b>{FACULTY}</b>", styles["Title"]),
        Paragraph("Rapport Budgétaire — Exercice 2024", styles["Heading2"]),
        Spacer(1, 12),
    ]
    header = ["Département","Catégorie","Type","Alloué (TND)","Consommé (TND)","Taux (%)"]
    cats = [("Salaires","personnel"),("Équipements","capital"),
            ("Fonctionnement","operational"),("Recherche","research"),("Infrastructures","infrastructure")]
    rows = [header]
    for dept in DEPARTMENTS:
        for cat, ctype in cats:
            alloc = round(random.uniform(20000, 200000), 2)
            cons  = round(alloc * random.uniform(0.5, 0.98), 2)
            rate  = round(cons/alloc*100, 1)
            rows.append([dept, cat, ctype, f"{alloc:,.2f}", f"{cons:,.2f}", f"{rate}%"])
    t = Table(rows, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#059669")),
        ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
        ("FONTSIZE",   (0,0), (-1,-1), 8),
        ("GRID",       (0,0), (-1,-1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f0fdf4")]),
    ]))
    story.append(t)
    doc.build(story)
    print(f"  ✓ {path.name}")

def make_excel_staff(path: Path):
    wb = openpyxl.Workbook()
    # Sheet 1 — Personnel
    ws = wb.active; ws.title = "Personnel"
    ws.append(["Matricule","Nom Complet","Département","Fonction","Type Contrat","Date Recrutement","Grade","Actif"])
    for i, name in enumerate(STAFF_NAMES):
        dept = random.choice(DEPARTMENTS)
        role = STAFF_ROLES[i % len(STAFF_ROLES)]
        contract = STAFF_CONTRACTS[i % len(STAFF_CONTRACTS)]
        hire = date(random.randint(2000, 2022), random.randint(1,12), 1)
        grade = random.choice(["A","B","C","Maître Assistant","Maître de Conf.","Professeur"])
        ws.append([f"STAFF{i+1:03d}", name, dept, role, contract, hire.isoformat(), grade, "Oui"])
    # Sheet 2 — Absences
    ws2 = wb.create_sheet("Absences")
    ws2.append(["Matricule","Mois","Jours Travail","Jours Présent","Jours Absent","Raison"])
    for i in range(len(STAFF_NAMES)):
        for m in range(1, 7):
            work = 22; absent = random.randint(0,3); pres = work - absent
            ws2.append([f"STAFF{i+1:03d}", date(2024, m, 1).isoformat(),
                        work, pres, absent, random.choice(["sick","personal","official","remote",""])])
    # Sheet 3 — Formations
    ws3 = wb.create_sheet("Formations")
    ws3.append(["Matricule","Formation","Type","Prestataire","Heures","Date Fin","Certifié","Année"])
    trainings = ["Pédagogie Active","Python Avancé","Management","Machine Learning",
                 "Communication","Langue Anglaise","Sécurité Réseau","Git & DevOps"]
    for i in range(min(30, len(STAFF_NAMES))):
        t = random.choice(trainings)
        ttype = random.choice(["pedagogical","technical","management","digital","language","research"])
        hours = random.choice([8,16,24,32,40])
        cert = random.choice(["Oui","Non"])
        ws3.append([f"STAFF{i+1:03d}", t, ttype, "ISET / ENSI / IHEC",
                    hours, date(2024, random.randint(1,12), 15).isoformat(), cert, "2024-2025"])
    wb.save(path)
    print(f"  ✓ {path.name}")

def make_excel_enrollment(path: Path):
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Inscriptions"
    ws.append(["Matricule","Nom Complet","Programme","Niveau","Statut","GPA","Année Acad."])
    for i, name in enumerate(TUNISIAN_NAMES):
        prog = random.choice(PROGRAMS)
        level = random.randint(1, prog[2])
        status = random.choices(
            ["enrolled","completed_year","dropped_out","graduated"],
            weights=[60, 25, 8, 7])[0]
        gpa = round(random.uniform(10.0, 18.0), 2)
        ws.append([f"ETU{i+1:03d}", name, prog[0], level, status, gpa, "2024-2025"])
    ws2 = wb.create_sheet("Présences")
    ws2.append(["Matricule","Code Cours","Date Séance","Créneau","Statut"])
    statuses = ["present"]*7 + ["absent","justified","late"]
    for i in range(50):
        for course in COURSES[:4]:
            for day_off in range(0, 60, 7):
                d = date(2024, 9, 15) + timedelta(days=day_off)
                ws2.append([f"ETU{i+1:03d}", course[0], d.isoformat(),
                            random.choice(["AM1","AM2","PM1","PM2"]),
                            random.choice(statuses)])
    wb.save(path)
    print(f"  ✓ {path.name}")

def make_excel_research(path: Path):
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Publications"
    ws.append(["Code Staff","Titre","Type","Année","Revue / Conférence","DOI","Indexé","International","Citations"])
    pub_types = ["journal_article","conference_paper","book_chapter","book","other"]
    venues = ["IEEE Transactions","Elsevier ESWA","Springer LNCS","ACM MM","TALN","IJCAI","AAAI","NeurIPS"]
    for i in range(25):
        staff_code = f"STAFF{random.randint(1,15):03d}"
        ws.append([staff_code,
            fake.sentence(nb_words=8).rstrip("."),
            random.choice(pub_types), random.randint(2020, 2024),
            random.choice(venues),
            f"10.{random.randint(1000,9999)}/{fake.lexify('????')}{random.randint(100,999)}",
            random.choice(["Scopus","WoS","DBLP","None"]),
            random.choice(["Oui","Non"]), random.randint(0,50)])
    ws2 = wb.create_sheet("Projets")
    ws2.append(["Titre","Statut","Date Début","Date Fin","Financement (TND)","Source","Type","International","Lead Staff"])
    for j in range(10):
        start = date(random.randint(2021,2023), random.randint(1,12), 1)
        end   = start + timedelta(days=random.randint(365, 1095))
        ws2.append([
            f"Projet {fake.word().capitalize()} {j+1}",
            random.choice(["active","completed","proposed"]),
            start.isoformat(), end.isoformat(),
            round(random.uniform(10000, 500000), 2),
            random.choice(["Ministère Recherche","EU Horizon","Banque Mondiale","Privé"]),
            random.choice(["national","european","bilateral","private","internal"]),
            random.choice(["Oui","Non"]),
            f"STAFF{random.randint(1,15):03d}",
        ])
    wb.save(path)
    print(f"  ✓ {path.name}")

def make_image_attendance(path: Path):
    W, H = 900, 600
    img = Image.new("RGB", (W, H), color=(250, 250, 255))
    draw = ImageDraw.Draw(img)
    try:
        font_h = ImageFont.truetype("arial.ttf", 18)
        font_b = ImageFont.truetype("arialbd.ttf", 20)
        font_s = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        font_h = font_b = font_s = ImageFont.load_default()
    draw.rectangle([(0,0),(W,60)], fill=(79, 70, 229))
    draw.text((20, 15), FACULTY, fill="white", font=font_b)
    draw.text((20, 75), "Feuille de Présence — Cours: INFO101 — Date: 15/01/2024 — Créneau: AM1", fill=(30,30,80), font=font_h)
    cols = ["Matricule", "Nom Complet", "Présent (✓/✗)","Signature"]
    col_x = [30, 130, 410, 560]
    draw.rectangle([(20,110),(W-20,135)], fill=(200,200,230))
    for cx, c in zip(col_x, cols):
        draw.text((cx, 114), c, fill=(20,20,80), font=font_s)
    for idx in range(15):
        y = 140 + idx*26
        bg = (245,245,255) if idx%2==0 else (255,255,255)
        draw.rectangle([(20, y),(W-20, y+24)], fill=bg)
        draw.text((col_x[0], y+4), f"ETU{idx+1:03d}", fill=(40,40,40), font=font_s)
        draw.text((col_x[1], y+4), TUNISIAN_NAMES[idx], fill=(40,40,40), font=font_s)
        draw.text((col_x[2]+20, y+4), random.choice(["✓","✓","✓","✗"]), fill=(20,120,20), font=font_s)
        draw.text((col_x[3]+10, y+4), "_________", fill=(150,150,150), font=font_s)
    img.save(path)
    print(f"  ✓ {path.name}")

if __name__ == "__main__":
    print("\n📁 Generating source files...\n")
    make_pdf_grades(BASE / "pdfs" / "grades_2024_S1.pdf")
    make_pdf_budget(BASE / "pdfs" / "budget_2024.pdf")
    make_excel_staff(BASE / "excel" / "staff_list.xlsx")
    make_excel_enrollment(BASE / "excel" / "enrollment_2024.xlsx")
    make_excel_research(BASE / "excel" / "research_data.xlsx")
    make_image_attendance(BASE / "images" / "attendance_sheet.png")
    print("\n✅ All source files generated.\n")
