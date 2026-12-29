"""Automatic research-area labels using the paper title and INSPIRE/arXiv metadata.

Rules are deliberately transparent. A paper receives its best matching area;
an optional record-ID override may supply one or more areas.
"""
import re

THEORY = 'quantum-fields-gravity-cosmology'
OBSERVATION = 'observational-cosmology'
FOUNDATIONS = 'quantum-information-gravity'
UNCLASSIFIED = 'unclassified'
AREAS = (THEORY, OBSERVATION, FOUNDATIONS)

# Prefer characteristic subject phrases over broad archive categories.
TITLE_RULES = (
    (FOUNDATIONS, (
        r'gravit\w*\s+mediat\w*\s+entangl\w*',
        r'gravity\s+induc\w*\s+entangl\w*',
        r'\b(algebraic\s+locc|locc|local operations and classical communication)\b',
        r'\bquantum foundations?\b', r'\bphase coupled interferometer\w*',
        r'\bquantum information\b', r'\bbell (inequalit|test|nonlocal)',
        r'\bentanglement (harvesting|witness|mediated)\b',
        r'\bclassical (mediator|mediation|communication)\b',
    )),
    (THEORY, (
        r'\b(generalized|higher form|biform|higher spin)\s+symmetr',
        r'\bsoft\s+(graviton|theorem|limit|photon)',
        r'\b(cosmological|inflationary|de sitter)\s+(correlator|bootstrap|wavefunction)',
        r'\bcorrelators?\b', r'\bquantum field (theor|in curved)',
        r'\bquantum cosmology\b', r'\b(relational time|physical clock|mellin space|mellin representation)\b',
        r'\b(ward identit|inflationary effective field|scattering amplitude)',
    )),
    (OBSERVATION, (
        r'\bintergalactic medium\b', r'\bhalo mass\b',
        r'\blarge scale structure\b', r'\bcosmic velocity\b',
        r'\bquasars?\b', r'\b(lyman alpha|reionization|standard sirens?)\b',
        r'\bhubble (constant|tension)\b', r'\bobservational\s+cosmolog',
        r'\bgravitational waves?\s+(observations?|data|catalog|inference|detection)',
        r'\b(gravitational wave|gw)\s+(cosmology|populations?|surveys?)',
        r'\b(cosmological|galaxy|astronomical)\s+(data|observations?|surveys?)',
    )),
)

def normalize_text(text):
    return re.sub(r'[^a-z0-9]+',' ',str(text or '').lower()).strip()

def subject_match(text):
    for area, patterns in TITLE_RULES:
        if any(re.search(pattern, text) for pattern in patterns):
            return area
    return None

def archive_area(category):
    category = str(category or '').lower()
    if category == 'quant-ph':
        return FOUNDATIONS
    if category.startswith('astro-ph'):
        return OBSERVATION
    if category.startswith(('hep-th','hep-ph','gr-qc','math-ph')):
        return THEORY
    return None

def classify(paper, overrides=None):
    override = (overrides or {}).get(str(paper.get('id')))
    if override is not None:
        if isinstance(override,str): override=[override]
        if not override or any(area not in AREAS for area in override):
            raise ValueError(f"Invalid publication-tag override for record {paper.get('id')}")
        return list(dict.fromkeys(override))
    # First use characteristic terms in the title. Then the primary archive.
    area = subject_match(normalize_text(paper.get('title')))
    if area: return [area]
    area = archive_area(paper.get('category'))
    if area: return [area]
    # A paper with no recognized primary subject may still have relevant keywords
    # or a cross-list. When they point in different directions, do not guess.
    keyword_areas={subject_match(normalize_text(k)) for k in paper.get('keywords',[]) if k}
    keyword_areas.discard(None)
    if len(keyword_areas)==1:return list(keyword_areas)
    archive_areas={archive_area(c) for c in paper.get('categories',[]) if c}
    archive_areas.discard(None)
    if len(archive_areas)==1:return list(archive_areas)
    return [UNCLASSIFIED]
