import copy
import unittest

from pypdf import PdfReader
from documentos_curriculo import build_resume_pdf
from modelo_curriculo import presentation, objective_for, valid_link, accent_id
from layout_curriculo import MARGIN, WIDTH, layout_resume


SAMPLE = {
    'name': 'Candidata de exemplo',
    'headline': 'Assistente administrativo',
    'contacts': ['candidata@example.test', '41996201002', 'Curitiba / PR'],
    'sections': [
        {'title': 'Objetivo profissional', 'content': 'Iniciar em uma oportunidade de apoio administrativo e desenvolver minhas habilidades.'},
        {'title': 'Habilidades', 'content': 'Organização; Trabalho em equipe; Comunicação; Informática básica'},
        {'title': 'Formação acadêmica', 'content': 'Cursando Superior\n\nAnálise e Desenvolvimento de Sistemas · Instituição de exemplo · Cursando · Previsão: 2028'},
        {'title': 'Experiência profissional', 'content': 'Aprendiz administrativo — Empresa de exemplo\nJovem Aprendiz\n10/01/2025 a 10/12/2025\nOrganização de documentos e apoio na atualização de planilhas.\n\nEstagiária de suporte — Empresa de exemplo\nEstágio\n10/01/2026 a atualmente\nApoio aos usuários e organização de equipamentos.'},
        {'title': 'Cursos e certificações', 'content': 'Pacote Office · Instituição de exemplo · 40h · Concluído · Conclusão: 2025\n\nComunicação · Instituição de exemplo · 20h · Concluído · Conclusão: 2026'},
        {'title': 'Idiomas', 'content': 'Português — Nativo; Inglês — Básico'},
        {'title': 'Informações adicionais', 'content': 'Manhã, Tarde'},
    ],
}


class ResumeLayoutTests(unittest.TestCase):
    def test_objectives_and_omissions(self):
        for mode in ('Estágio', 'Jovem Aprendiz', 'CLT'):
            for area in ('', 'Tecnologia'):
                for course in ('', 'Informática'):
                    text = objective_for(mode, area, course)
                    self.assertIn(mode, text)
                    self.assertEqual('na área de' in text, bool(area) and mode != 'Jovem Aprendiz')
                    self.assertEqual('no curso de' in text, bool(course) and mode == 'Estágio')
        self.assertEqual(objective_for('', 'TI', ''), '')
        model = presentation(dict(name='Ana', contacts=['', 'ana@example.test'], sections=[]))
        self.assertEqual(model['contacts'], [{'label': 'E-MAIL:', 'value': 'ana@example.test'}])
        self.assertEqual(model['sections'], [])
        self.assertEqual(accent_id('red'), 'preto')
        for url in ('javascript:alert(1)', 'https://', 'https://a b', 'https://[', 'https://a/'+'x'*500):
            self.assertFalse(valid_link(url))
        self.assertTrue(valid_link('https://example.test/perfil'))

    def test_profile_contract_defaults_are_unambiguous(self):
        from dados_perfil import defaults, hydrate_profile
        profile = dict(desired_area='Administração')
        goals = defaults(profile)['goals']
        for modes, name in [(['aprendiz'], 'Jovem Aprendiz'), (['estagio'], 'Estágio'),
                            (['clt'], 'CLT'), (['clt','aprendiz'], ''), ([], '')]:
            fields = hydrate_profile(profile, {'goals':dict(goals,contracts=modes)})['resume_fields']
            self.assertEqual(fields['modality'], name)
            self.assertEqual(fields['objective_area'], 'Administração')

    def test_course_optional_details_and_page_breaks(self):
        from dados_perfil import curriculum_record
        item = dict(name='Excel', institution='Escola', hours='', year='')
        for hours, year, expected in [('', '', ''), ('20', '', ' (Carga horária: 20h)'),
                                      ('', '2025', ' (Ano: 2025)'), ('20', '2025', ' (Carga horária: 20h | Ano: 2025)')]:
            self.assertEqual(curriculum_record('courses', dict(item,hours=hours,year=year)), 'Excel — Escola' + expected)
        sample = dict(SAMPLE, sections=[dict(title='Formação acadêmica',content='\n\n'.join(
            'Formação %d — Escola\nStatus: Cursando' % i for i in range(55))),
            dict(title='Idiomas',content='Português')])
        pages = PdfReader(build_resume_pdf(sample)).pages
        self.assertGreater(len(pages), 1)
        for page in pages:
            text = page.extract_text().strip()
            self.assertFalse(text.endswith(('FORMAÇÃO ACADÊMICA', 'HABILIDADES E COMPETÊNCIAS')))
            for i in range(55):
                if 'Formação %d — Escola' % i in text:
                    self.assertIn('Status: Cursando', text.split('Formação %d — Escola' % i)[1])

    def test_semantic_rows_and_legacy_skill_fallback(self):
        data = dict(SAMPLE, sections=[
            dict(title='Formação acadêmica', content='Tecnologia — Escola\nStatus: Cursando\n\nOutra linha livre'),
            dict(title='Experiência profissional', content='Aprendiz | Empresa\n04/2026 – Atual\nJovem Aprendiz\nDescrição\n\nMais texto — complemento\n- Um\n• Dois\n* Três'),
            dict(title='Cursos e certificações', content='Anotação livre\n\nCurso — Escola (Ano: 2025)'),
            dict(title='Habilidades', content='Excel; Organização'),
            dict(title='Conhecimentos Técnicos', content='Excel; Planilhas'),
            dict(title='Competências Comportamentais', content='excel'),
            dict(title='Idiomas', content='Inglês — Básico; Espanhol'),
        ])
        sections = presentation(data)['sections']
        formation, experience, courses, skills = sections
        self.assertEqual(formation['records'][0][0]['runs'][-1]['text'], 'Cursando')
        self.assertEqual(formation['records'][0][0]['runs'][-1]['face'], 'italic')
        rows, = experience['records']
        self.assertEqual(''.join(r['text'] for r in rows[0]['runs']), 'Empresa — Aprendiz (04/2026 - Emprego atual)')
        self.assertEqual([row['runs'][0]['text'] for row in rows[-3:]], ['Um', 'Dois', 'Três'])
        for row in layout_resume(data)['pages'][0]:
            if row['kind'] == 'text' and row['runs'][0]['text'] in ('Um', 'Dois', 'Três'):
                self.assertFalse(row['bullet'])
                self.assertEqual(row['x'], MARGIN)
        self.assertEqual(courses['records'][1][0]['runs'][-1]['text'], 'Escola (2025)')
        self.assertEqual([record[0]['runs'][0]['text'] for record in skills['records']],
                         ['Conhecimentos Técnicos:', 'Idiomas:'])
        self.assertEqual([r['runs'][0]['text'] for r in skills['records'][1][1:]], ['Inglês (básico);', 'Espanhol.'])
        data['sections'] = [dict(title='Habilidades', content='Organização.')]
        self.assertEqual(presentation(data)['sections'][0]['records'][0][1]['runs'][0]['text'], 'Organização.')

    def test_experience_avoids_repeating_cargo_but_keeps_distinct_contract(self):
        data = dict(SAMPLE, sections=[
            dict(title='Experiências e atividades relevantes',
                 content='Aprendiz administrativo | Empresa\n04/2026 – Atual\nJovem Aprendiz\n\n'
                         'Estagiária de suporte | Empresa\n03/2026\nEstágio\n\n'
                         'Assistente de projetos | Empresa\n03/2026\nCLT'),
            dict(title='Formação acadêmica', content='Tecnologia — Escola\nStatus: Cursando · Previsão: 2028'),
        ])
        formation, experiences = presentation(data)['sections']
        self.assertEqual(experiences['title'], 'EXPERIÊNCIAS PROFISSIONAIS')
        self.assertEqual([item[0]['runs'][-1]['text'] for item in experiences['records']],
                         [' (04/2026 - Emprego atual)', ' (03/2026)', ' (03/2026 · CLT)'])
        self.assertEqual(formation['records'][0][0]['runs'][-1]['text'], 'Cursando · Previsão de Término: 2028')

    def test_column_threshold_and_spacing(self):
        for count in (3, 4, 5):
            data = dict(SAMPLE, sections=[
                dict(title='Cursos e certificações', content='\n\n'.join(f'Curso {i} — Escola' for i in range(count))),
                dict(title='Habilidades', content='; '.join(f'Item {i}' for i in range(count))),
            ])
            elements = layout_resume(data)['pages'][0]
            courses = {item['runs'][0]['text']: item for item in elements
                       if item['kind'] == 'text' and item['runs'][0]['text'].startswith('Curso ')}
            bullets = {item['runs'][0]['text']: item for item in elements if item.get('bullet')}
            self.assertEqual(set(item['x'] for item in courses.values()), {36, 315} if count >= 4 else {36})
            self.assertEqual(set(item['x'] for item in bullets.values()), {72, 351} if count >= 4 else {72})
            self.assertEqual(courses['Curso 1']['y'] - courses['Curso 0']['y'], 28)
            self.assertEqual(bullets['Item 1;']['y'] - bullets['Item 0;']['y'], 20)
            self.assertIn(f'Item {count-1}.', bullets)
            if count >= 4:
                self.assertEqual(courses[f'Curso {(count+1)//2}']['y'], courses['Curso 0']['y'])

    def test_contact_groups_wrap_intact_and_long_name_uses_two_lines(self):
        email = 'contato' * 24 + '@example.test'
        link = 'https://example.test/' + 'carreira-' * 35
        name = 'Candidata de exemplo com muitos sobrenomes ' * 4
        data = dict(SAMPLE, name=name, contacts=['Curitiba / PR', '', email], link=link)
        elements = layout_resume(data)['pages'][0]
        contacts = [item for item in elements if item['kind'] == 'text' and any(
            item['runs'][0]['text'].startswith(label) for label in ('Curitiba', 'E-MAIL:', 'CONTATO:', 'LINK:'))]
        self.assertEqual(len(contacts), 3)
        self.assertEqual([v['runs'][-1]['text'] for v in contacts], ['Curitiba – PR', email, link])
        self.assertEqual(len(set(v['y'] for v in contacts)), 3)
        self.assertTrue(all(v['x'] + v['width'] <= WIDTH - MARGIN + .001 for v in contacts))
        names = [v for v in elements[:2] if v['runs'][0]['face'] == 'title']
        self.assertEqual(len(names), 2)
        self.assertTrue(all(v['runs'][0]['size'] == 20 for v in names))
        reader = PdfReader(build_resume_pdf(data))
        content = reader.pages[0].get_contents().operations
        scales = [float(args[0]) for args, op in content if op == b'Tz']
        self.assertTrue(any(scale < 100 for scale in scales))
        self.assertEqual(scales[-1], 100)
        annotation, = reader.pages[0]['/Annots']
        self.assertEqual(annotation.get_object()['/A']['/URI'], link)

    def test_accent_brush_keeps_alpha_and_unstyled_text_stays_regular(self):
        data = dict(SAMPLE, accent='vinho', sections=[dict(title='Objetivo profissional', content='Texto livre')])
        page = PdfReader(build_resume_pdf(data)).pages[0]
        brushes = list(page.images)
        self.assertEqual(len(brushes), 1)
        self.assertEqual(brushes[0].image.getpixel((100, 0))[:3], (127, 29, 29))
        self.assertEqual(brushes[0].image.getchannel('A').getextrema(), (0, 255))
        model = layout_resume(data)
        row = next(v for v in model['pages'][0] if v['kind']=='text' and v['runs'][0]['text']=='Texto livre')
        self.assertEqual(row['runs'][0]['face'], 'regular')
        self.assertEqual(row['runs'][0]['tone'], 'body')
        self.assertEqual(layout_resume(SAMPLE)['color'], '#000000')

    def test_one_page_embedded_fonts_and_unchanged_data(self):
        original = copy.deepcopy(SAMPLE)
        reader = PdfReader(build_resume_pdf(SAMPLE))
        self.assertEqual(len(reader.pages), 1)
        self.assertEqual(reader.metadata.author, SAMPLE['name'])
        self.assertEqual(reader.metadata.title, 'Currículo – ' + SAMPLE['name'])
        self.assertEqual(reader.trailer['/Root']['/Lang'], 'pt-BR')
        text = reader.pages[0].extract_text()
        for value in ('CANDIDATA DE EXEMPLO', 'Análise e Desenvolvimento de Sistemas', '(41) 99620-1002', 'Pacote Office', '01/2026 - Emprego atual'):
            self.assertIn(value, text)
        fonts = [font.get_object() for font in reader.pages[0]['/Resources']['/Font'].values()]
        self.assertTrue(any('Bold' in str(font.get('/BaseFont')) and '/FontFile2' in font['/FontDescriptor'] for font in fonts if '/FontDescriptor' in font))
        self.assertEqual(SAMPLE, original)

    def test_long_records_wrap_and_keep_last_content(self):
        sample = copy.deepcopy(SAMPLE)
        sample['name'] = 'Nome extenso de exemplo ' * 8
        sample['sections'][3]['content'] += '\n\n' + ('Texto longo com acentuação e conteúdo preservado. ' * 500) + '\nFIM DO REGISTRO'
        reader = PdfReader(build_resume_pdf(sample))
        self.assertGreater(len(reader.pages), 1)
        self.assertNotIn('página 1 de', reader.pages[0].extract_text())
        self.assertIn(f'página 2 de {len(reader.pages)}', reader.pages[1].extract_text())
        text = '\n'.join(page.extract_text() for page in reader.pages)
        self.assertIn('FIM DO REGISTRO', text)
        self.assertIn('Informações adicionais'.upper(), text)
