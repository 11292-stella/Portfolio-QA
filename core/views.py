import re

from django.contrib import messages
from django.shortcuts import render, get_object_or_404
from .models import Project, Skill, Experience
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from .models import Project, Skill, Experience, ExperienceHighlight, Formazione
from .forms import ExperienceHighlightForm, ContactForm


# Tecnologie mostrate come badge nella card "Progetti personali" della home
TECH_PROGETTI_PERSONALI = [
    "ASP.NET Core", "Angular", "Flutter", "Django", "PostgreSQL",
    "Robot Framework", "Playwright", "Selenium", "Appium", "Cucumber",
    "Docker", "GitLab CI", "GitHub Actions",
]

# Tecnologie mostrate come badge nella card "The New Own" della home
TECH_TNO = ["Playwright", "Python", "Pytest", "Confluence", "Jira", "GitHub", "Vercel", "Supabase"]


def build_video_embed(progetto):
    """Prepara i dati per l'embed video: priorità al file caricato, poi al link esterno."""
    if not progetto:
        return None

    if progetto.video_file:
        return {'type': 'video', 'src': progetto.video_file.url}

    url = progetto.video_demo_url
    if not url:
        return None

    youtube_match = re.search(
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([\w-]+)', url
    )
    if youtube_match:
        return {'type': 'iframe', 'src': f'https://www.youtube.com/embed/{youtube_match.group(1)}'}

    vimeo_match = re.search(r'vimeo\.com/(?:video/)?(\d+)', url)
    if vimeo_match:
        return {'type': 'iframe', 'src': f'https://player.vimeo.com/video/{vimeo_match.group(1)}'}

    loom_match = re.search(r'loom\.com/(?:share|embed)/([\w-]+)', url)
    if loom_match:
        return {'type': 'iframe', 'src': f'https://www.loom.com/embed/{loom_match.group(1)}'}

    if re.search(r'\.(mp4|webm|mov)(\?.*)?$', url, re.IGNORECASE):
        return {'type': 'video', 'src': url}

    # fallback: prova comunque in iframe
    return {'type': 'iframe', 'src': url}


def build_experience_sim(experience):
    """Dati per la simulazione animata di un'esperienza, presi dagli highlight nel database."""
    if not experience:
        return {'dataset': [], 'all_tech': []}
    highlights = experience.highlights.prefetch_related('tecnologie').order_by('ordine')
    dataset = []
    all_tech = []
    for h in highlights:
        tech = [t.nome for t in h.tecnologie.all()]
        for nome in tech:
            if nome not in all_tech:
                all_tech.append(nome)
        dataset.append({
            'azione': h.get_azione_display(),
            'area': h.get_area_display(),
            'tech': tech,
            'dettaglio': h.dettaglio,
            'ordine': h.ordine,
        })
    return {'dataset': dataset, 'all_tech': all_tech}


def _build_home_context(contact_form=None):
    # Possono esserci più progetti principali (card grandi in cima): il più recente per primo
    principali = list(Project.objects.filter(progetto_principale=True).order_by('-data_creazione'))
    progetto_principale = principali[0] if principali else None
    progetti = Project.objects.exclude(pk__in=[p.pk for p in principali]).order_by('-in_evidenza', '-data_creazione')
    skills = Skill.objects.all().order_by('categoria', 'nome')

    skills_by_category = {}
    for s in skills:
        skills_by_category.setdefault(s.get_categoria_display(), []).append(s.nome)

    exp_sellogic = Experience.objects.filter(azienda__icontains='Sellogic').first()
    exp_iliad = Experience.objects.filter(azienda__icontains='Iliad').first()
    exp_personali = Experience.objects.filter(azienda__icontains='Progetti personali').first()
    exp_tno = Experience.objects.filter(azienda__icontains='The New Own').first()

    sellogic_tech = []
    if exp_sellogic:
        sellogic_tech = Skill.objects.filter(
            highlights__experience=exp_sellogic
        ).distinct().order_by('nome')

    principale_video = build_video_embed(progetto_principale)
    progetti_principali = [{'progetto': p, 'video': build_video_embed(p)} for p in principali]

    formazioni = Formazione.objects.prefetch_related('highlights__tecnologie').order_by('ordine')

    formazione_sim = []
    for f in formazioni:
        primo_highlight = f.highlights.all().first() if hasattr(f, 'highlights') else None
        if not primo_highlight:
            continue
        formazione_sim.append({
            'titolo': f.titolo,
            'istituto': f.istituto,
            'periodo': f.periodo_label,
            'dettaglio': primo_highlight.testo,
            'tech': [t.nome for t in primo_highlight.tecnologie.all()],
        })

    return {
        'progetto_principale': progetto_principale,
        'principale_video': principale_video,
        'progetti_principali': progetti_principali,
        'progetti': progetti,
        'skills_by_category': skills_by_category,
        'exp_sellogic': exp_sellogic,
        'exp_iliad': exp_iliad,
        'exp_personali': exp_personali,
        'exp_tno': exp_tno,
        'tech_tno': TECH_TNO,
        'tech_personali': TECH_PROGETTI_PERSONALI,
        'sellogic_tech': sellogic_tech,
        'sellogic_sim': build_experience_sim(exp_sellogic),
        'iliad_sim': build_experience_sim(exp_iliad),
        'formazioni': formazioni,
        'formazione_sim': formazione_sim,
        'contact_form': contact_form if contact_form is not None else ContactForm(),
    }


def home(request):
    context = _build_home_context()
    return render(request, 'core/home.html', context)


def contact_create(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Messaggio inviato! Ti risponderò il prima possibile.")
            return redirect('/#contatti')
        else:
            messages.error(request, "Controlla i campi evidenziati qui sotto.")
            context = _build_home_context(contact_form=form)
            return render(request, 'core/home.html', context)
    return redirect('/#contatti')


def metodo(request):
    return render(request, 'core/metodo.html')


def recruiter(request):
    """Pagina per recruiter: CV (PDF e Word) e scheda candidato da scaricare + dati principali."""
    return render(request, 'core/recruiter.html')


def project_detail(request, slug):
    progetto = get_object_or_404(Project, slug=slug)

    tech_names = set(t.nome.lower() for t in progetto.tecnologie.all())
    report_types = []
    if 'robot framework' in tech_names:
        # Report REALE della suite Robot Framework (gestionale Angular): sostituisce le
        # simulazioni, perché qui Playwright è solo il motore di Browser Library / dei test API .NET.
        report_types.append('robot')
    else:
        if 'cypress' in tech_names:
            report_types.append('cypress')
        if 'playwright' in tech_names:
            report_types.append('playwright')
        if 'appium' in tech_names:
            report_types.append('appium')

    video_embed = build_video_embed(progetto)

    context = {'progetto': progetto, 'report_types': report_types, 'video_embed': video_embed}
    return render(request, 'core/project_detail.html', context)

@login_required
def highlight_create(request, experience_id):
    experience = get_object_or_404(Experience, id=experience_id)

    if request.method == 'POST':
        form = ExperienceHighlightForm(request.POST)
        if form.is_valid():
            highlight = form.save(commit=False)
            highlight.experience = experience
            highlight.save()
            form.save_m2m()  # necessario per salvare il campo ManyToMany (tecnologie)
            return redirect('core:home')
    else:
        form = ExperienceHighlightForm()

    context = {'form': form, 'experience': experience}
    return render(request, 'core/highlight_form.html', context)
