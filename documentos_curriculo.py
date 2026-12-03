"""Valida PDFs enviados e monta o documento do currículo com layout consistente."""
import io
from modelo_curriculo import presentation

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
    parts = [model['name'], ' | '.join(item['value'] for item in model['contacts']), model['headline']]
    for section in model['sections']:
        parts.append(section['title'])
        for item in section['records']:
            parts.extend(''.join(span['text'] for span in row['runs']) for row in item)
    return "\n".join(filter(None, parts))


def build_resume_pdf(data):
    from PIL import Image
    from reportlab.lib.colors import HexColor
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen.canvas import Canvas
    from layout_curriculo import BRUSH, FONTS, HEIGHT, WIDTH, layout_resume

    model = layout_resume(data)
    colors = {'body': '#000000', 'gray': '#595959', 'accent': model['color']}
    stream = io.BytesIO()
    canvas = Canvas(stream, pagesize=(WIDTH, HEIGHT), lang='pt-BR')
    canvas.setTitle(f"Currículo – {data['name']}")
    canvas.setAuthor(data['name'])
    with Image.open(BRUSH) as image:
        colored = Image.new('RGBA', image.size, colors['accent'])
        colored.putalpha(image.getchannel('A'))
    texture = ImageReader(colored)
    for page in model['pages']:
        for item in page:
            x, y = item['x'], HEIGHT - item['y']
            if item['kind'] == 'brush':
                canvas.drawImage(texture, x, y - item['height'], item['width'], item['height'], mask='auto')
                continue
            if item['bullet']:
                canvas.setFillColor(HexColor(colors['body']))
                canvas.circle(x - 15, y + 4, 3, stroke=0, fill=1)
            text = canvas.beginText(x, y)
            text.setHorizScale(100 * item['scale'])
            for span in item['runs']:
                text.setFont(FONTS[span['face']], span['size'])
                text.setFillColor(HexColor(colors[span['tone']]))
                text.textOut(span['text'])
            canvas.drawText(text)
            if item['href']:
                canvas.linkURL(item['href'], (x, y - 3, x + item['width'], y + 10), relative=0)
        canvas.showPage()
    canvas.save()
    stream.seek(0)
    return stream
