"""Apresentação compartilhada pelas versões históricas, prévia e PDF."""
import re
import unicodedata
from urllib.parse import urlsplit

PALETTE = {
    "preto": ("Preto", "#000000"),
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
    return value if isinstance(value, str) and value in PALETTE else "preto"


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


def period_text(value):
    date = r'(?:\d{2}/)?\d{2}/\d{4}'
    match = re.fullmatch(fr'({date})(?: (?:–|-|a) ({date}|Atual|atualmente|Emprego atual|término não informado))?', value)
    if not match:
        return ""
    start, end = match.groups()
    if end in {'atualmente', 'Atual', 'Emprego atual'}:
        return start[-7:] + ' - Emprego atual'
    return start[-7:] + ' - ' + end[-7:] if end and end != 'término não informado' else start[-7:]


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


def run(text, face='regular', tone='body', size=11):
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    return dict(text=text, face=face, tone=tone, size=size)


def line(*runs, bullet=False, gap=0):
    return dict(runs=[span for span in runs if span['text']], bullet=bullet, gap=gap)


def skill_items(title, content):
    items = []
    seen = set()
    for value in re.split(r'[;,\n]+', content):
        value = BULLET.sub('', value.strip()).rstrip(';. ').strip()
        if title == 'Idiomas':
            value = re.sub(fr'\s+—\s+({LEVELS})$', lambda m: ' (' + m[1].lower() + ')', value, flags=re.I)
        key = ' '.join(value.casefold().split())
        if value and key != 'não informado' and key not in seen:
            items.append(value)
            seen.add(key)
    return items


def record(group, title, content):
    if title in LABELS:
        items = skill_items(title, content)
        if not items:
            return []
        return [line(run(title + ':', 'bold')), *[
            line(run(item + ('.' if i == len(items) - 1 else ';')), bullet=True)
            for i, item in enumerate(items)
        ]]

    first, *rest = [row.strip() for row in content.splitlines()]
    if group == EDUCATION:
        first = FORECAST.sub('Previsão de Término: ', first)
        if rest and rest[0].startswith('Status:'):
            status = FORECAST.sub('Previsão de Término: ', rest.pop(0)[7:].strip())
        else:
            status = ''
        pieces = first.split(' · ')
        for i, piece in enumerate(pieces[1:], 1):
            if re.match(r'^(Cursando|Concluído|Interrompido|Trancado|Previsão de Término:|Conclusão:|Ano:|Ano informado:)(?:$|:| )',
                        piece, re.IGNORECASE):
                first = ' - '.join(pieces[:i][::-1]) if i == 2 else ' · '.join(pieces[:i])
                status = ' · '.join(filter(None, [*pieces[i:], status]))
                break
    pieces = SEPARATOR.split(first, maxsplit=1)
    head, sep, tail = pieces if len(pieces) == 3 else (first, '', '')

    if group == EXPERIENCE and not BULLET.match(first):
        period = contract = ''
        while rest:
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
            contract = ''
        meta = ' · '.join(filter(None, [period, contract]))
        runs = [run(tail, 'bold'), run(' — ', tone='gray')] if tail else []
        runs.append(run(head, 'bold'))
        if meta:
            runs.append(run(' (' + meta + ')', 'italic', 'gray', 9))
        result = [line(*runs)]
    elif group == EDUCATION:
        # Os registros estruturados antigos guardam o curso antes da instituição.
        runs = [run(tail + ' - ' + head if sep else head)]
        if status:
            runs.extend([run(' - ', tone='gray'), run(status, 'italic', 'gray')])
        result = [line(*runs)]
    elif group == COURSES:
        # Aceita tanto os registros estruturados quanto os históricos separados por pontos médios.
        legacy = first.split(' · ')
        if len(legacy) > 1 and not sep:
            head, institution, *details = legacy
            tail = institution + (' (' + ' · '.join(details) + ')' if details else '')
        else:
            tail = re.sub(r' \(([^()]*)\)$', lambda m: ' (' + re.sub(
                r'(?:Carga horária|Ano): ', '', m[1]).replace(' | ', ' · ') + ')', tail)
        result = [line(run(BULLET.sub('', head), 'bold'), *(
            [run(' – ', tone='gray'), run(tail, 'italic', 'gray')] if tail else []))]
    else:
        result = [line(run(BULLET.sub('', first)))]

    gap = 0
    for value in rest:
        if not value:
            gap = 3
            continue
        if value.casefold() == 'não informado':
            continue
        if group == EXPERIENCE:
            value = BULLET.sub('', value)
        result.append(line(run(value), gap=gap))
        gap = 0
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
            contacts[0].append(re.sub(r" / ([^/]+)$", r" – \1", value))
    link = data.get('link') if valid_link(data.get('link')) else ''
    contact_rows = [dict(label=label, value=value) for label, values in
                    zip(('', 'CONTATO:', 'E-MAIL:'), contacts) for value in values]
    if link:
        contact_rows.append(dict(label='LINK:', value=link, href=link))
    groups = {title: [] for title in (OBJECTIVE, EDUCATION, EXPERIENCE, COURSES, SKILLS)}
    additional = []
    sections = data.get("sections", [])
    skill_labels = ('Conhecimentos Técnicos', 'Competências Comportamentais')
    skill_sets = {title: set() for title in skill_labels}
    for section in sections:
        title = section['title'].strip()
        if title in skill_sets:
            skill_sets[title].update(value.casefold()
                                     for value in skill_items(title, section['content']))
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
                rows = record(group, title, part.strip())
                if rows:
                    dest.append(rows)
    groups[ADDITIONAL] = additional
    accent = accent_id(data.get('accent'))
    return dict(name=data['name'].upper(), headline=data.get('headline', '').strip(), contacts=contact_rows,
                accent=accent, color=PALETTE[accent][1],
                sections=[dict(title=key.upper(), kind=key, records=rows) for key, rows in groups.items() if rows])
