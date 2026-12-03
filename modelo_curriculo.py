"""Apresentação compartilhada pelas versões históricas, prévia e PDF."""
import re
import unicodedata
from urllib.parse import urlsplit

PALETTE = {
    "marinho": ("Azul-marinho", "#0F2942"), "azul": ("Azul", "#0369A1"),
    "verde": ("Verde", "#166534"), "vinho": ("Vinho", "#7F1D1D"),
    "grafite": ("Grafite", "#1F2937"), "roxo": ("Roxo", "#5B21B6"),
}
EDUCATION = "Formação acadêmica"
EXPERIENCE = "Experiências profissionais"
COURSES = "Cursos complementares e certificações"
SKILLS = "Habilidades e competências"
ADDITIONAL = "Informações adicionais"
OBJECTIVE = "Objetivo profissional"
LABELS = {"Habilidades": "Habilidades", "Conhecimentos Técnicos": "Conhecimentos Técnicos",
          "Competências Comportamentais": "Competências Comportamentais", "Idiomas": "Idiomas"}
GROUPS = {"Curso em andamento ou concluído": EDUCATION, "Experiência profissional": EXPERIENCE,
          "Experiências e atividades relevantes": EXPERIENCE,
          "Experiências acadêmicas e projetos": EXPERIENCE, "Cursos e certificações": COURSES,
          **dict.fromkeys(LABELS, SKILLS)}


def accent_id(value):
    return value if isinstance(value, str) and value in PALETTE else "marinho"


def valid_link(value):
    if not isinstance(value, str) or len(value) > 500 or re.search(r'[\s\\<>"\'\x00-\x1f\x7f]', value):
        return False
    try:
        url = urlsplit(value)
        return url.scheme in ("https", "http") and bool(url.hostname) and url.username is None and url.port != 0
    except ValueError:
        return False


def objective_for(mode, area, course):
    area = f" na área de {area}" if area else ""
    if mode == "Estágio":
        learning = f"aplicar os conhecimentos adquiridos no curso de {course} e " if course else ""
        return f"Busco oportunidade de Estágio{area}, visando {learning}desenvolver minhas habilidades profissionais."
    if mode == "Jovem Aprendiz":
        return ("Busco oportunidade como Jovem Aprendiz para iniciar minha trajetória profissional, "
                "contribuindo com dedicação, facilidade de aprendizado e trabalho em equipe.")
    if mode == "CLT":
        return f"Busco minha primeira oportunidade efetiva (CLT){area}, com foco em crescimento profissional e entrega de resultados."
    return ""


CONTRACTS = {
    'Jovem Aprendiz': r'\baprendiz\b',
    'Estágio': r'\b(?:estagio|estagiari[oa])\b',
    'CLT': r'\bclt\b',
    'Outra experiência': r'\boutra experiencia\b',
}
FORECAST = re.compile(r'\bPrevisão\s*:\s*(?=\d{4}\b)', re.IGNORECASE)
LEVELS = 'básico|intermediário|avançado|fluente|nativo'
SEPARATOR = re.compile(r'( [|—] )')
BULLET = re.compile(r'^[-•*]\s+')


def line(text="", *, bold="", detail="", bullet=False, role=""):
    return dict(text=text, bold=bold, detail=detail, bullet=bullet, role=role)


def period_text(value):
    date = r'(?:\d{2}/)?\d{2}/\d{4}'
    match = re.fullmatch(fr'({date})(?: (?:–|a) ({date}|Atual|atualmente|término não informado))?', value)
    if not match:
        return ""
    start, end = match.groups()
    if end in {'atualmente', 'Atual'}:
        return start[-7:] + ' – Emprego atual'
    return start[-7:] + ' – ' + end[-7:] if end and end != 'término não informado' else start[-7:]


def experience_blocks(parts):
    blocks = []
    for part in parts:
        head, *rest = part.splitlines()
        # Um título com metadados distingue outro vínculo de um parágrafo da descrição.
        metadata = rest and (period_text(rest[0].strip()) or rest[0].strip() in CONTRACTS)
        if not blocks or (SEPARATOR.search(head) and metadata):
            blocks.append(part)
        else:
            blocks[-1] += '\n\n' + part
    return blocks


def record(group, title, content):
    if group == EDUCATION:
        content = FORECAST.sub('Previsão de Término: ', content)
    first, *rest = [row.strip() for row in content.splitlines()]
    if title in LABELS:
        if title == 'Idiomas':
            items = [v.strip() for v in re.split(r'[;,\n]+', content) if v.strip()]
            content = ', '.join(re.sub(fr'\s+—\s+({LEVELS})$', lambda m: ' (' + m[1].lower() + ')', v, flags=re.I)
                                for v in items)
        return [line(" " + content, bold=LABELS[title] + ":", bullet=True)]
    if group not in (EDUCATION, EXPERIENCE, COURSES):
        return [line(content)]

    pieces = SEPARATOR.split(first, maxsplit=1)
    head, sep, tail = pieces if len(pieces) == 3 else (first, '', '')
    if group == EXPERIENCE and sep:
        sep = ' | '
    detail = ""
    if group == COURSES and sep:
        match = re.search(r' \((?:Carga horária|Ano):.*\)$', tail)
        if match:
            detail, tail = match[0], tail[:match.start()]
    if BULLET.match(first):
        result = [line(BULLET.sub('', first), bullet=True)]
    else:
        result = [line(sep + tail if sep else head, bold=head if sep else '', detail=detail,
                       bullet=group == COURSES, role='experience-title' if group == EXPERIENCE and sep else '')]
    if group == EXPERIENCE:
        period = contract = ""
        while rest and (not period or not contract):
            value = rest[0]
            if not period and period_text(value):
                period = period_text(rest.pop(0))
            elif not contract and value in CONTRACTS:
                contract = rest.pop(0)
            else:
                break
        role_title = ''.join(char for char in unicodedata.normalize('NFKD', head.casefold())
                             if not unicodedata.combining(char))
        if contract and re.search(CONTRACTS[contract], role_title):
            contract = ""
        if period or contract:
            result.append(line(detail=' · '.join(filter(None, [period, contract])), role='experience-meta'))
    gap = False
    for value in rest:
        if not value:
            gap = True
            continue
        role = 'paragraph-start' if gap else ''
        if group == EDUCATION and value.startswith('Status:') and value[7:].strip():
            result.append(line(bold='Status:', detail=' ' + value[7:].strip(), role=role))
        else:
            result.append(line(BULLET.sub('', value), bullet=bool(BULLET.match(value)), role=role))
        gap = False
    return result


def presentation(data):
    contacts = [[], [], []]
    for value in data.get("contacts", []):
        value = value.strip()
        if not value or value.casefold() == "não informado":
            continue
        if re.fullmatch(r'(?:\d{10,11}|\(\d{2}\) ?\d{4,5}-\d{4})', value):
            contacts[1].append(re.sub(r'^(\d{2})(\d{4,5})(\d{4})$', r'(\1) \2-\3', value))
        elif "@" in value:
            contacts[2].append(value)
        else:
            contacts[0].append(re.sub(r" / ([^/]+)$", r" - \1", value))
    groups = {title: [] for title in (OBJECTIVE, EDUCATION, EXPERIENCE, COURSES, SKILLS)}
    additional = []
    sections = data.get("sections", [])
    skill_labels = ('Conhecimentos Técnicos', 'Competências Comportamentais')
    skill_sets = {title: set() for title in skill_labels}
    for section in sections:
        title = section['title'].strip()
        if title in skill_sets:
            skill_sets[title].update(' '.join(value.casefold().split())
                                     for value in re.split(r'[;,\n]+', section['content']) if value.strip())
    for section in sections:
        title = section["title"].strip()
        if not title:
            continue
        if any(skill_sets.values()) and title == 'Habilidades':
            continue
        if title in skill_sets and skill_sets[title]:
            other = skill_labels[1 - skill_labels.index(title)]
            competing = skill_sets[other]
            if skill_sets[title] < competing or (title == skill_labels[1] and skill_sets[title] == competing):
                continue
        group = GROUPS.get(title, title)
        parts = re.split(r'\n\s*\n', section["content"].strip())
        if group == EXPERIENCE and any(parts):
            parts = experience_blocks(parts)
        elif title in LABELS:
            parts = [section['content'].strip()]
        for part in parts:
            if part.strip() and part.strip().casefold() != "não informado":
                dest = additional if group == ADDITIONAL else groups.setdefault(group, [])
                dest.append(record(group, title, part.strip()))
    groups[ADDITIONAL] = additional
    return dict(name=data["name"].upper(), headline=data.get("headline", "").strip(), contact=" | ".join(v for part in contacts for v in part),
                link=data.get("link") if valid_link(data.get("link")) else "",
                accent=accent_id(data.get("accent")), color=PALETTE[accent_id(data.get("accent"))][1],
                sections=[dict(title=k.upper(), records=v, is_experience=k == EXPERIENCE) for k, v in groups.items() if v])

