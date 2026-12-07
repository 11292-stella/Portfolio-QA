import json

import pytest
from django.urls import reverse

from core.models import ContactMessage, Project, Skill

pytestmark = pytest.mark.django_db


def test_home_risponde_anche_con_database_vuoto(client):
    response = client.get(reverse("core:home"))
    assert response.status_code == 200
    assert "Stella Marucelli" in response.content.decode()


def test_home_mostra_progetti_e_dati_delle_simulazioni(client, dati_portfolio):
    html = client.get(reverse("core:home")).content.decode()
    assert "Restaurant Management System" in html
    assert "Cypress E2E" in html
    assert 'id="sellogic-sim-data"' in html
    assert 'id="iliad-sim-data"' in html
    assert "core/js/home.js" in html


def test_home_elenca_le_skill_per_categoria(client, dati_portfolio):
    response = client.get(reverse("core:home"))
    skills = response.context["skills_by_category"]
    assert skills["Framework / Tool di test"] == ["Cypress", "Playwright"]
    assert "Linguaggio" in skills


def test_dati_simulazione_sellogic_nel_json(client, dati_portfolio):
    response = client.get(reverse("core:home"))
    sim = response.context["sellogic_sim"]
    assert json.dumps(sim)  # serializzabile per json_script
    assert sim["dataset"][0]["dettaglio"] == "framework E2E con Page Object Model"


def test_progetto_principale_escluso_dalla_lista(client, dati_portfolio):
    response = client.get(reverse("core:home"))
    assert dati_portfolio["principale"] not in response.context["progetti"]
    assert response.context["progetto_principale"] == dati_portfolio["principale"]


def test_dettaglio_progetto(client, dati_portfolio):
    url = reverse("core:project_detail", args=["restaurant-management-system"])
    response = client.get(url)
    assert response.status_code == 200
    assert response.context["video_embed"] == {"type": "video", "src": "https://example.com/demo.mp4"}
    assert response.context["report_types"] == ["playwright"]


def test_dettaglio_progetto_robot_mostra_il_report_reale(client, skills):
    """Un progetto Robot Framework mostra il report reale, non la simulazione Playwright di Sellogic."""
    robot = Skill.objects.create(nome="Robot Framework", categoria="framework")
    progetto = Project.objects.create(
        nome="Robot Framework E2E", slug="robot-e2e", descrizione="Suite E2E in Robot Framework.",
    )
    progetto.tecnologie.add(robot, skills["playwright"])  # Playwright qui è solo il motore di Browser Library
    response = client.get(reverse("core:project_detail", args=["robot-e2e"]))
    html = response.content.decode()
    assert response.context["report_types"] == ["robot"]
    assert "report di esecuzione (reale)" in html
    assert "Sellogic E2E Suite" not in html
    assert "204 != 409" in html


def test_dettaglio_progetto_inesistente_404(client):
    response = client.get(reverse("core:project_detail", args=["non-esiste"]))
    assert response.status_code == 404


def test_contatto_valido_viene_salvato(client):
    response = client.post(reverse("core:contact_create"), {
        "nome": "Recruiter", "email": "hr@example.com", "messaggio": "Ciao Stella, ti va di sentirci?",
    })
    assert response.status_code == 302
    assert response["Location"] == "/#contatti"
    messaggio = ContactMessage.objects.get()
    assert messaggio.email == "hr@example.com"
    assert messaggio.letto is False


@pytest.mark.parametrize("dati", [
    {"nome": "", "email": "hr@example.com", "messaggio": "ciao"},
    {"nome": "Recruiter", "email": "non-una-email", "messaggio": "ciao"},
    {"nome": "Recruiter", "email": "hr@example.com", "messaggio": ""},
])
def test_contatto_non_valido_non_viene_salvato(client, dati):
    response = client.post(reverse("core:contact_create"), dati)
    assert response.status_code == 200
    assert response.context["contact_form"].errors
    assert ContactMessage.objects.count() == 0


def test_get_su_contatti_rimanda_alla_home(client):
    response = client.get(reverse("core:contact_create"))
    assert response.status_code == 302


def test_form_highlight_richiede_login(client, dati_portfolio):
    url = reverse("core:highlight_create", args=[dati_portfolio["sellogic"].id])
    response = client.get(url)
    assert response.status_code == 302
    assert "/accounts/login/" in response["Location"]


def test_file_media_inesistente_404(client):
    assert client.get("/media/project_videos/non-esiste.mp4").status_code == 404


def test_pagina_metodo(client):
    response = client.get(reverse("core:metodo"))
    assert response.status_code == 200
    html = response.content.decode()
    for sezione in ('id="flusso"', 'id="report"', 'id="progress"', 'id="ai"'):
        assert sezione in html
    assert "PROGRESS.md" in html
    assert "Impronto" not in html


def test_home_rimanda_alla_pagina_metodo(client):
    html = client.get(reverse("core:home")).content.decode()
    assert reverse("core:metodo") in html


def test_pagina_recruiter_con_download(client):
    response = client.get(reverse("core:recruiter"))
    assert response.status_code == 200
    html = response.content.decode()
    for file in ("Stella_Marucelli_CV_v7.pdf", "Stella_Marucelli_CV.docx", "Scheda_candidato_Stella_Marucelli.pdf"):
        assert file in html
    assert "25.000" in html
    assert "Impronto" not in html


def test_navbar_rimanda_alla_pagina_recruiter(client):
    html = client.get(reverse("core:home")).content.decode()
    assert reverse("core:recruiter") in html


def test_home_mostra_il_banner_per_i_recruiter(client):
    html = client.get(reverse("core:home")).content.decode()
    assert 'id="per-i-recruiter"' in html
    assert "Scheda_candidato_Stella_Marucelli.pdf" in html
    assert "nav-recruiter-pill" in html


def test_la_pagina_recruiter_non_mostra_la_pillola_che_rimanda_a_se_stessa(client):
    html = client.get(reverse("core:recruiter")).content.decode()
    assert "nav-recruiter-pill" not in html


def test_file_scaricabili_esistono_negli_static():
    from django.contrib.staticfiles import finders
    for file in ("core/cv/Stella_Marucelli_CV_v7.pdf", "core/cv/Stella_Marucelli_CV.docx",
                 "core/cv/Scheda_candidato_Stella_Marucelli.pdf"):
        assert finders.find(file), f"manca il file statico {file}"


def test_home_mostra_l_esperienza_progetti_personali_dal_2024(client):
    """La migrazione 0013 crea l'esperienza "Progetti personali" (2024 — oggi), come nel CV."""
    html = client.get(reverse("core:home")).content.decode()
    assert 'id="esperienza-progetti-personali"' in html
    assert "Full Stack Developer &amp; Test Automation" in html
    assert "2024 — oggi" in html


def test_pagina_recruiter_mostra_la_data_di_nascita(client):
    html = client.get(reverse("core:recruiter")).content.decode()
    assert "11/02/1992" in html


def test_home_mostra_l_esperienza_the_new_own(client):
    """La migrazione 0015 crea l'esperienza "The New Own" (da novembre 2026, in corso)."""
    html = client.get(reverse("core:home")).content.decode()
    assert 'id="esperienza-the-new-own"' in html
    assert "QA Automation Tester (collaborazione)" in html
    assert "Playwright + Python" in html


def test_progetto_eco_nel_silenzio_creato_dalla_migrazione(client):
    """La migrazione 0015 aggiunge Eco nel Silenzio ai progetti e alla card "Progetti personali".
    (Il conftest svuota i progetti: qui rilanciamo la funzione della migrazione.)"""
    import importlib
    from django.apps import apps
    migrazione = importlib.import_module("core.migrations.0015_eco_nel_silenzio_e_the_new_own")
    migrazione.aggiungi(apps, None)
    migrazione.aggiungi(apps, None)  # una seconda volta non deve creare doppioni
    assert Project.objects.filter(slug="eco-nel-silenzio").count() == 1
    progetto = Project.objects.get(slug="eco-nel-silenzio")
    assert progetto.in_evidenza and not progetto.progetto_principale
    assert {"Spring Boot", "RabbitMQ"} <= set(progetto.tecnologie.values_list("nome", flat=True))
    html = client.get(reverse("core:home")).content.decode()
    assert html.count("Eco nel Silenzio (in sviluppo)") == 1
    dettaglio = client.get(reverse("core:project_detail", args=["eco-nel-silenzio"]))
    assert dettaglio.status_code == 200
