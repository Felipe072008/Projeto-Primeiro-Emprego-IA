"""Valida PDFs enviados e monta o documento do currículo com layout consistente."""
import io
import re
from pathlib import Path
from modelo_curriculo import presentation
from xml.sax.saxutils import escape

from pypdf import PdfReader

MAX_PDF_BYTES = 8 * 1024 * 1024
MAX_PDF_PAGES = 20
MAX_RESUME_TEXT = 24000


class InvalidPDF(ValueError):
    pass


def inspect_pdf(content):
    if not content or len(content) > MAX_PDF_BYTES:
        raise InvalidPDF("Envie um PDF não vazio de até 8 MB.")
    if not content.startswith(b"%PDF-"):
        raise InvalidPDF("O conteúdo do arquivo não é um PDF válido. Exporte seu currículo como PDF e tente novamente.")
    try:
        reader = PdfReader(io.BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise InvalidPDF("O PDF está protegido por senha. Envie uma cópia sem senha.")
        page_count = len(reader.pages)
        if not 1 <= page_count <= MAX_PDF_PAGES:
            raise InvalidPDF(f"O currículo deve ter entre 1 e {MAX_PDF_PAGES} páginas.")
        texts = []
        for page in reader.pages:
            # Force parsing of each page before accepting it for storage.
            text = page.extract_text() or ""
            texts.append(text)
            if sum(map(len, texts)) > MAX_RESUME_TEXT:
                raise InvalidPDF("O PDF tem texto demais para um currículo. Envie uma versão mais objetiva.")
        text = "\n".join(texts).strip()
    except InvalidPDF:
        raise
    except Exception as exc:
        raise InvalidPDF("Não foi possível abrir este PDF. O arquivo pode estar incompleto ou corrompido.") from exc
    return {"text": text, "pages": page_count, "words": len(text.split()), "readable": len(text.strip()) >= 60}


def text_from_resume(data):
    model = presentation(data)
    parts = [model['name'], model['contact'], model['link'], model['headline']]
    for section in model['sections']:
        parts.append(section['title'])
        for item in section['records']:
            parts.extend(row['bold'] + row['text'] + row['detail'] for row in item)
    return "\n".join(filter(None, parts))


def safe_text(value):
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(value))
    return escape(text).replace("\n", "<br/>")


def build_resume_pdf(data):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import CondPageBreak, HRFlowable, Paragraph, SimpleDocTemplate, Spacer, KeepTogether

    fonts = Path(__file__).resolve().parent / 'fonts' / 'curriculo'
    if 'ResumeLiberation' not in pdfmetrics.getRegisteredFontNames():
        for suffix, face in (('', 'Regular'), ('Bold', 'Bold'), ('Italic', 'Italic'), ('BoldItalic', 'BoldItalic')):
            pdfmetrics.registerFont(TTFont('ResumeLiberation' + suffix, str(fonts / f'LiberationSans-{face}.ttf')))
        pdfmetrics.registerFontFamily('ResumeLiberation', normal='ResumeLiberation', bold='ResumeLiberationBold',
                                      italic='ResumeLiberationItalic', boldItalic='ResumeLiberationBoldItalic')

    model = presentation(data)
    accent = model['color']
    gray = '#475569'
    text_color = '#1E293B'
    margin = 1.8 * cm
    usable = A4[0] - 2 * margin

    def style(name, size, leading, color, *, bold=False, **options):
        return ParagraphStyle(name, fontName='ResumeLiberationBold' if bold else 'ResumeLiberation',
                              fontSize=size, leading=leading, textColor=colors.HexColor(color), **options)

    def width(value, size):
        return pdfmetrics.stringWidth(value, 'ResumeLiberationBold', size)

    display_name = ' '.join(model['name'].split())
    size = next((size for size in range(24, 17, -1) if width(display_name, size) <= usable), 18)
    name_text = safe_text(display_name)
    if width(display_name, size) > usable:
        words = display_name.split()
        splits = [(' '.join(words[:i]), ' '.join(words[i:])) for i in range(1, len(words))]
        if splits:
            left, right = min(splits, key=lambda pair: max(width(value, size) for value in pair))
            name_text = safe_text(left) + '<br/>' + safe_text(right)

    class ResumeCanvas(Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.saved_pages = []

        def showPage(self):
            self.saved_pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self.saved_pages)
            for state in self.saved_pages:
                self.__dict__.update(state)
                if self._pageNumber > 1:
                    self.setFont('ResumeLiberation', 8)
                    self.setFillColor(colors.HexColor(gray))
                    footer = f"{' '.join(data['name'].split())} · página {self._pageNumber} de {total}"
                    while pdfmetrics.stringWidth(footer, 'ResumeLiberation', 8) > usable:
                        short_name = footer.rsplit(' · ', 1)[0].rstrip('…')[:-1]
                        footer = f"{short_name}… · página {self._pageNumber} de {total}"
                    self.drawRightString(A4[0] - margin, margin / 2, footer)
                super().showPage()
            super().save()

    name = style('Name', size, size * 1.2, accent, bold=True, alignment=1)
    contact = style('Contacts', 10, 14, gray, alignment=1, spaceBefore=3)
    heading = style('Heading', 12, 15, accent, bold=True, spaceBefore=18, spaceAfter=3, keepWithNext=True)
    first_heading = ParagraphStyle('FirstHeading', parent=heading, spaceBefore=14)
    body = style('Body', 10, 14, text_color, allowOrphans=0, allowWidows=0)
    bullet = ParagraphStyle('Bullet', parent=body, leftIndent=12, bulletIndent=1, bulletFontName='ResumeLiberation')
    exp_title = ParagraphStyle('ExperienceTitle', parent=body, fontSize=10.5)
    exp_meta = ParagraphStyle('ExperienceMeta', parent=body, fontSize=9.5, spaceAfter=3)
    stream = io.BytesIO()
    document = SimpleDocTemplate(stream, pagesize=A4, leftMargin=margin-6, rightMargin=margin-6,
                                 topMargin=margin-6, bottomMargin=margin-6,
                                 title=f"Currículo – {data['name']}", author=data['name'], lang='pt-BR')
    story = [Paragraph(name_text, name)]
    for value in (model['contact'], model['link'], model['headline']):
        if value:
            story.append(Paragraph(safe_text(value), contact))
    story.extend([Spacer(1, 12), HRFlowable(width='100%', thickness=1.5, color=colors.HexColor(accent))])
    for section_index, section in enumerate(model['sections']):
        experience = section['is_experience']
        label = Paragraph(safe_text(section['title']), heading if section_index else first_heading)
        rule = HRFlowable(width='100%', thickness=.75, color=colors.HexColor('#CBD5E1'), spaceAfter=6)
        rule.keepWithNext = True
        _, heading_height = label.wrap(usable, A4[1])
        story.extend([CondPageBreak(heading_height + label.getSpaceBefore() + 40), label, rule])
        for item_index, item in enumerate(section['records']):
            paragraphs = []
            for row in item:
                text = ('<b>' + safe_text(row['bold']) + '</b>' + safe_text(row['text'])
                        + '<font color="#475569">' + safe_text(row['detail']) + '</font>')
                styles = {'experience-title': exp_title, 'experience-meta': exp_meta}
                row_style = styles.get(row['role'], bullet if row['bullet'] else body)
                paragraph = Paragraph(text, row_style, bulletText='•' if row['bullet'] else None)
                if row['role'] == 'paragraph-start':
                    paragraph.spaceBefore = 3
                paragraphs.append(paragraph)
            if item_index:
                paragraphs[0].spaceBefore = 9 if experience else 3
            if sum(p.wrap(usable, A4[1])[1] for p in paragraphs) <= 6 * 14:
                story.append(KeepTogether(paragraphs))
            else:
                story.extend(paragraphs)
    document.build(story, canvasmaker=ResumeCanvas)
    stream.seek(0)
    return stream
