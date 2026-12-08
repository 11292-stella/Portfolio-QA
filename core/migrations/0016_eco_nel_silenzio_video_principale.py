"""Eco nel Silenzio diventa progetto principale, con il video demo.

Migrazione di dati: gira da sola al deploy su Render (build.sh esegue migrate).
Il video sta negli static del repo (core/static/core/video/), così non sparisce ai deploy.
Eco nel Silenzio è il progetto principale più recente, quindi in home esce per primo,
sopra QA Scenari AI (i principali sono ordinati dal più recente).
Un video già scelto dall'admin non viene sovrascritto.
"""
from django.db import migrations

SLUG = "eco-nel-silenzio"
VIDEO = "/static/core/video/eco-nel-silenzio-demo.mp4"


def metti_in_primo_piano(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    progetto = Project.objects.filter(slug=SLUG).first()
    if progetto is None:
        return
    if not progetto.video_demo_url and not progetto.video_file:
        progetto.video_demo_url = VIDEO
    progetto.progetto_principale = True
    progetto.in_evidenza = True
    progetto.save()


def togli_dal_primo_piano(apps, schema_editor):
    Project = apps.get_model("core", "Project")
    progetto = Project.objects.filter(slug=SLUG).first()
    if progetto is None:
        return
    if progetto.video_demo_url == VIDEO:
        progetto.video_demo_url = None
    progetto.progetto_principale = False
    progetto.save()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0015_eco_nel_silenzio_e_the_new_own"),
    ]

    operations = [
        migrations.RunPython(metti_in_primo_piano, togli_dal_primo_piano),
    ]
