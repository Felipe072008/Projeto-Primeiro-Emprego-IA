"""Posições em pontos A4 compartilhadas pelo PDF e pela prévia SVG."""
from functools import lru_cache
from itertools import zip_longest
from pathlib import Path
import re

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from modelo_curriculo import COURSES, EDUCATION, EXPERIENCE, SKILLS, presentation, run

WIDTH, HEIGHT = A4
MARGIN = 36
USABLE = WIDTH - 2 * MARGIN
LEADING = 13
STATIC = Path(__file__).resolve().parent / 'static'
BRUSH = STATIC / 'img' / 'linha-pincel.png'
FONTS = {
    'regular': 'Carlito-Regular', 'bold': 'Carlito-Bold',
    'italic': 'Carlito-Italic', 'bolditalic': 'Carlito-BoldItalic',
    'title': 'LibreBodoni-Bold',
}


@lru_cache(maxsize=1)
def register_fonts():
    for font in FONTS.values():
        pdfmetrics.registerFont(TTFont(font, str(STATIC / 'fonts' / 'curriculo' / (font + '.ttf'))))


def width(span):
    return pdfmetrics.stringWidth(span['text'], FONTS[span['face']], span['size'])


def wrap(runs, limit):
    """Quebra por palavra e só divide uma palavra quando ela excede a coluna inteira."""
    row, pending = [], []
    used = 0
    for span in runs:
        for word in re.findall(r'\S+|\s+', span['text']):
            chunk = {**span, 'text': ' ' if word.isspace() else word}
            if word.isspace():
                pending = [chunk] if row else []
                continue
            space = sum(map(width, pending))
            if row and used + space + width(chunk) > limit:
                yield row
                row, pending, used = [], [], 0
            if pending:
                row.extend(pending)
                used += space
                pending = []
            while width(chunk) > limit:
                step = max(1, int(len(chunk['text']) * limit / width(chunk)))
                piece = {**chunk, 'text': chunk['text'][:step]}
                while step > 1 and width(piece) > limit:
                    step -= 1
                    piece['text'] = chunk['text'][:step]
                row.append(piece)
                yield row
                row, used = [], 0
                chunk = {**chunk, 'text': chunk['text'][step:]}
            if chunk['text']:
                row.append(chunk)
                used += width(chunk)
    if row:
        yield row


def text_line(runs, x=MARGIN, *, bullet=False, scale=1, href=''):
    # Recompõe palavras adjacentes do mesmo estilo para seleção e leitura do texto.
    merged = []
    for span in runs:
        if merged and all(merged[-1][key] == span[key] for key in ('face', 'tone', 'size')):
            merged[-1]['text'] += span['text']
        else:
            merged.append(dict(span))
    size = max(span['size'] for span in merged)
    face = 'title' if merged[0]['face'] == 'title' else 'regular'
    font = FONTS[face]
    descent = pdfmetrics.getDescent(font, size)
    return dict(kind='text', x=x, y=0, baseline=size + descent, runs=merged, scale=scale,
                width=sum(map(width, merged)) * scale, bullet=bullet, href=href)


def brush(x, y, width, height):
    return dict(kind='brush', x=x, y=y, width=width, height=height)


def place(line, y):
    return {**line, 'y': y if line['kind'] == 'brush' else y + line['baseline']}


def fit_line(runs, x=MARGIN, limit=USABLE, href=''):
    total = sum(map(width, runs))
    return text_line(runs, x, scale=min(1, limit / total) if total else 1, href=href)


def name_lines(name):
    for size in range(28, 19, -1):
        span = run(name, 'title', 'accent', size)
        if width(span) <= USABLE:
            return [text_line([span])]
    rows = list(wrap([span], USABLE))
    if len(rows) <= 2:
        return [text_line(row) for row in rows]
    words = name.split()
    candidates = [(' '.join(words[:i]), ' '.join(words[i:])) for i in range(1, len(words))]
    if not candidates:  # Nome composto por uma palavra excepcionalmente longa.
        pivot = len(name) // 2
        candidates = [(name[:pivot], name[pivot:])]
    parts = min(candidates, key=lambda pair: max(width(run(v, 'title', size=20)) for v in pair))
    return [fit_line([run(value, 'title', 'accent', 20)]) for value in parts]


def header(model):
    items = []
    name = ' '.join(model['name'].split())
    names = name_lines(name) if name else []
    for i, row in enumerate(names):
        items.append(place(row, 63 + i * 24))
    extra = max(0, len(names) - 1) * 24
    headlines = list(wrap([run(' '.join(model['headline'].split()))], USABLE))
    for i, row in enumerate(headlines):
        items.append(place(text_line(row), 101 + extra + i * LEADING))
    extra += max(0, len(headlines) - 1) * LEADING
    items.append(brush(MARGIN, 126 + extra, USABLE, 4.5))

    groups = []
    for contact in model['contacts']:
        label = contact['label']
        value = ' '.join(contact['value'].split())
        runs = [run(label + ' ', 'bold'), run(value)] if label else [run(value, 'bold')]
        if not runs[-1]['text']:
            continue
        groups.append(fit_line(runs, href=contact.get('href', '')))
    rows = []
    for group in groups:
        if not rows or sum(v['width'] + 12 for v in rows[-1]) + group['width'] > USABLE:
            rows.append([])
        rows[-1].append(group)
    for i, row in enumerate(rows):
        x = MARGIN
        gap = (USABLE - sum(v['width'] for v in row)) / max(1, len(row) - 1)
        for group in row:
            items.append(place(dict(group, x=x), 146 + extra + i * LEADING))
            x += group['width'] + gap
    return items, 169 + extra + max(0, len(rows) - 1) * LEADING if rows else 153 + extra


def record_rows(record, x=MARGIN, limit=USABLE, *, indent=18, description=False):
    rows = []
    for i, row in enumerate(record):
        inset = indent if row['bullet'] else 0
        for j, spans in enumerate(wrap(row['runs'], limit - inset)):
            gap = 0 if not rows else LEADING
            if j == 0 and rows:
                gap += row['gap']
                if i == 1 and description:
                    gap += 8.5
            rows.append((gap, [text_line(spans, x + inset, bullet=row['bullet'] and not j)]))
    return rows


def column_rows(records, step, *, bullets=False):
    two = len(records) >= 4
    middle = (len(records) + 1) // 2 if two else len(records)
    base = 54 if bullets else MARGIN
    columns = (records[:middle], records[middle:])
    right = base + 279
    limit = right - base - 18 if two else WIDTH - MARGIN - base
    right_limit = WIDTH - MARGIN - right
    groups = []
    for left, second in zip_longest(*columns):
        a = record_rows(left, base, limit)
        b = record_rows(second, right, right_limit) if second else []
        rows = []
        for index, pair in enumerate(zip_longest(a, b)):
            entries = [entry for entry in pair if entry]
            gap = max(entry[0] for entry in entries) if index else (step if groups else 0)
            rows.append((gap, [line for entry in entries for line in entry[1]]))
        groups.extend([rows] if len(rows) <= 6 else [[row] for row in rows])
    return groups


def body_groups(section):
    kind, records = section['kind'], section['records']
    if kind == COURSES:
        return column_rows(records, 28)
    if kind == SKILLS:
        groups = []
        for label, *items in records:
            rows = column_rows([[item] for item in items], 20, bullets=True)
            first, *rest = rows
            first[0] = (20, first[0][1])
            heading = (20 if groups else 0, [text_line(label['runs'])])
            if 1 + sum(map(len, rows)) <= 6:
                groups.append([heading, *first, *(row for group in rest for row in group)])
            else:
                groups.append([heading, *first])
                groups.extend(rest)
        return groups
    groups = []
    for record in records:
        rows = record_rows(record, description=kind == EXPERIENCE)
        if rows:
            spacing = 24.5 if kind == EXPERIENCE else LEADING + (8 if kind == EDUCATION else 3)
            rows[0] = (spacing if groups else 0, rows[0][1])
            groups.extend([rows] if len(rows) <= 6 else [[row] for row in rows])
    return groups


def section_start(title):
    label = fit_line([run(title, 'title', 'accent', 16)])
    elements = [label]
    remaining = USABLE - label['width'] - 6
    if remaining > 0:
        elements.append(brush(MARGIN + label['width'] + 6, 0, remaining, 3.5))
    return elements


def layout_resume(data):
    register_fonts()
    model = presentation(data)
    start, first_y = header(model)
    pages = [start]
    y = first_y
    for index, section in enumerate(model['sections']):
        groups = body_groups(section)
        if not groups:
            continue
        first, *groups = groups
        if len(first) == 1 and groups:
            first = [*first, *groups.pop(0)]
        first[0] = (29, first[0][1])
        heading = (27 if index else 0, section_start(section['title']))
        for group in [[heading, *first], *groups]:
            height = sum(gap for gap, _ in group)
            if y + height + 11 > HEIGHT - MARGIN:
                pages.append([])
                y = MARGIN - group[0][0]
            for gap, lines in group:
                y += gap
                pages[-1].extend(place(element, y + (3.7 if element['kind'] == 'brush' else 0))
                                 for element in lines)

    for page_number, page in enumerate(pages[1:], 2):
        label = f"{' '.join(data['name'].split())} · página {page_number} de {len(pages)}"
        footer = text_line([run(label, tone='gray', size=8)])
        footer['x'] = WIDTH - MARGIN - footer['width']
        if footer['x'] < MARGIN:
            footer = fit_line(footer['runs'])
        page.append(place(footer, HEIGHT - MARGIN / 2 - 4))
    return dict(pages=pages, width=WIDTH, height=HEIGHT, name=model['name'],
                accent=model['accent'], color=model['color'])
