"""Aggiunge al portfolio il progetto "Eco nel Silenzio" (microservizi, in sviluppo)
e l'esperienza "The New Own" (collaborazione da remoto come QA Automation Tester, da novembre 2026).
Aggiunge anche Eco nel Silenzio all'elenco dell'esperienza "Progetti personali".

Migrazione di dati: gira da sola al deploy su Render (build.sh esegue migrate),
così i contenuti compaiono senza doverli inserire a mano dall'admin.
Se il progetto o l'esperienza esistono già non vengono toccati (si possono sempre modificare dall'admin).
"""
import datetime

from django.db import migrations

SLUG = "eco-nel-silenzio"

DESCRIZIONE = (
    "Lettore di PDF con voce narrante, costruito a microservizi. Carichi un racconto in PDF e l'applicazione "
    "lo mostra come un libro aperto: a sinistra il testo con la frase letta evidenziata, a destra illustrazioni "
    "d'atmosfera, e intanto una voce legge frase per frase e gira pagina da sola. "
    "Progetto in sviluppo: lo sto costruendo per imparare l'architettura a microservizi con Spring Boot.\n\n"
    "Architettura: monorepo con un servizio Spring Boot (Java 21) per ogni compito, dietro un API Gateway "
    "(Spring Cloud Gateway). Il servizio libri riceve il PDF, estrae il testo con PDFBox e lo divide in pagine "
    "e frasi (PostgreSQL + Flyway); il servizio voce trasforma le frasi in mp3; il servizio immagini gestisce "
    "il catalogo delle atmosfere; il frontend è in React + Vite.\n\n"
    "RabbitMQ: quando il lettore apre una pagina, libri manda in coda le frasi della pagina successiva e voce le "
    "prepara in anticipo, così l'audio è già pronto. I due servizi non si conoscono: il contratto è il JSON. "
    "Messaggi con scadenza (TTL 5 minuti), una frase alla volta, messaggi rotti scartati senza giri infiniti; "
    "se RabbitMQ è spento la lettura funziona lo stesso.\n\n"
    "La voce, tutta in locale e gratuita: Piper (voce italiana) come server HTTP in Docker, da circa 3800 ms a "
    "100-300 ms per frase; voce clonata con Chatterbox sulla GPU, da pochi secondi di registrazione. Se una voce "
    "non risponde la frase passa alla successiva, fino alla voce del browser: il sistema degrada invece di rompersi. "
    "Cache su disco con pulizia automatica (LRU) e protezione dal path traversal sul catalogo immagini.\n\n"
    "Test: i test nascono insieme al codice (piramide dei test). Oltre 100 test tra unit (JUnit, AssertJ, Mockito), "
    "controller (MockMvc) e integrazione con Testcontainers (PostgreSQL e RabbitMQ veri in Docker). "
    "In arrivo: E2E con Playwright, pipeline GitHub Actions e un servizio con Ollama che sceglie l'atmosfera del libro."
)

TECNOLOGIE = [
    ("Java", "linguaggio"),
    ("Spring Boot", "framework"),
    ("Spring Cloud Gateway", "framework"),
    ("RabbitMQ", "database"),
    ("PostgreSQL", "database"),
    ("Docker", "ci_cd"),
    ("React", "framework"),
    ("Testcontainers", "framework"),
    ("JUnit 5", "framework"),
]

TNO_AZIENDA = "The New Own"

TNO_DESCRIZIONE = (
    "Startup e-commerce di moda (Roma). Collaborazione da remoto in un team internazionale, "
    "con comunicazione in inglese.\n\n"
    "• Suite di test end-to-end con Playwright + Python sul sito: login, catalogo con filtri e ordinamento, "
    "area cliente, versione mobile.\n"
    "• Test plan e documentazione QA su Confluence, bug e attività su Jira, sprint di 2 settimane.\n"
    "• Lavoro su GitHub con branch e Pull Request; sito su Vercel e database su Supabase."
)

PERSONALI_AZIENDA = "Progetti personali"
PERSONALI_RIGA = (
    "• Eco nel Silenzio (in sviluppo) — lettore di PDF con voce narrante a microservizi: Spring Boot, "
    "Spring Cloud Gateway, RabbitMQ, PostgreSQL, React, voce in locale con Piper e Chatterbox in Docker; "
    "test con JUnit, MockMvc e Testcontainers."
)


def aggiungi(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    Skill = apps.get_model("core", "Skill")
    Experience = apps.get_model("core", "Experience")

    if not Project.objects.filter(slug=SLUG).exists():
        progetto = Project.objects.create(
            nome="Eco nel Silenzio – lettore di PDF con voce narrante, a microservizi",
            slug=SLUG,
            descrizione=DESCRIZIONE,
            repo_url="https://github.com/11292-stella/Eco-Nel-Silenzio",
            in_evidenza=True,
        )
        for nome, categoria in TECNOLOGIE:
            skill = Skill.objects.filter(nome__iexact=nome).first()
            if skill is None:
                skill = Skill.objects.create(nome=nome, categoria=categoria)
            progetto.tecnologie.add(skill)

    if not Experience.objects.filter(azienda__icontains=TNO_AZIENDA).exists():
        Experience.objects.create(
            ruolo="QA Automation Tester (collaborazione)",
            azienda=TNO_AZIENDA,
            data_inizio=datetime.date(2026, 11, 1),
            data_fine=None,  # in corso: in pagina si legge "Nov 2026 — oggi"
            descrizione=TNO_DESCRIZIONE,
        )

    personali = Experience.objects.filter(azienda__icontains=PERSONALI_AZIENDA).first()
    if personali and "Eco nel Silenzio" not in personali.descrizione:
        testo = personali.descrizione
        # la riga nuova va subito dopo l'introduzione, prima degli altri progetti
        segno = "\n\n• "
        if segno in testo:
            prima, dopo = testo.split(segno, 1)
            personali.descrizione = f"{prima}\n\n{PERSONALI_RIGA}\n• {dopo}"
        else:
            personali.descrizione = f"{testo}\n{PERSONALI_RIGA}"
        personali.save()


def rimuovi(apps, schema_editor):
    apps.get_model("core", "Project").objects.filter(slug=SLUG).delete()
    apps.get_model("core", "Experience").objects.filter(azienda=TNO_AZIENDA).delete()
    personali = apps.get_model("core", "Experience").objects.filter(azienda=PERSONALI_AZIENDA).first()
    if personali and PERSONALI_RIGA in personali.descrizione:
        personali.descrizione = personali.descrizione.replace(PERSONALI_RIGA + "\n", "").replace("\n" + PERSONALI_RIGA, "")
        personali.save()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0014_progetto_qa_scenari_ai"),
    ]

    operations = [
        migrations.RunPython(aggiungi, rimuovi),
    ]
