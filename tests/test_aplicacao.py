import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import app as site
import catalogo_oportunidades
import analise_curriculo
from pypdf import PdfWriter
from documentos_curriculo import build_resume_pdf, inspect_pdf, InvalidPDF


def historical_catalog(test):
    """Os cenários de outubro usam o acervo arquivado, sem reativar ofertas no catálogo atual."""
    archive = Path(__file__).resolve().parents[1] / 'data/historico/catalogo-antes-revisao-2026-11-09.json'
    records = json.loads(archive.read_text(encoding='utf-8'))
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    for kind in ('jobs', 'courses'):
        Path(folder.name, kind + '.json').write_text(json.dumps(records[kind]), encoding='utf-8')
    test.catalog_patch = patch.object(catalogo_oportunidades, 'DATA_DIR', Path(folder.name))
    test.catalog_patch.start()
    test.addCleanup(test.catalog_patch.stop)


class SiteTests(unittest.TestCase):
    def setUp(self):
        historical_catalog(self)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        self.db_patch = patch.object(site, 'DATABASE', directory / 'test.db')
        self.files_patch = patch.object(site, 'UPLOAD_DIR', directory)
        self.db_patch.start(); self.files_patch.start()
        self.addCleanup(self.db_patch.stop); self.addCleanup(self.files_patch.stop)
        site.app.config.update(TESTING=True)
        site.init_db()
        self.client = site.app.test_client()
        self.client.environ_base['HTTP_X_REQUESTED_WITH'] = 'FirstJob'
        self.client.post('/api/auth/register', json={'terms_accepted':True,'terms_version':site.TERMS_VERSION,'name':'Pessoa de Teste', 'email':'teste@example.com', 'password':'teste1234'})

    def pdf(self):
        return build_resume_pdf({'name':'Pessoa de Teste', 'headline':'Tecnologia', 'contacts':['teste@example.com'], 'sections':[{'title':'Formação', 'content':'Ensino médio concluído em 2025. Desenvolvi um projeto escolar com Python e Git.'}]}).getvalue()

    def test_resume_additional_information_starts_blank(self):
        user = {'name': 'Pessoa de Teste', 'email': 'teste@example.test'}
        profile = {'resume_fields': {'additional_information': 'Manhã, Tarde'}}
        data = site.resume_payload(user, profile)
        self.assertFalse(any(s['title'] == 'Informações adicionais' for s in data['sections']))
        data = site.resume_payload(user, profile, {'additional_information': 'Texto informado manualmente'})
        self.assertIn({'title': 'Informações adicionais', 'content': 'Texto informado manualmente'}, data['sections'])

    def test_preview_version_color_link_and_stored_objective(self):
        from modelo_curriculo import PALETTE
        from pypdf import PdfReader
        fields = dict(full_name='Ana', email='', location='Curitiba / PR', modality='Estágio',
                      objective_course='Gestão', technical_skills='<img src=x>', link='https://example.test/ana')
        for path in ('preview', 'generate'):
            self.assertEqual(self.client.post('/api/resumes/'+path,json=dict(fields,link='javascript:abc')).status_code,400)
        proof = self.client.post('/api/resumes/preview',json=fields).json['resume']
        self.assertEqual(self.client.get('/api/resumes').json['resumes'], [])
        self.assertIn('&lt;img src=x&gt;', proof['preview_html'])
        self.assertNotIn('INFORMAÇÕES ADICIONAIS', proof['preview_html'])
        saved = self.client.post('/api/resumes/generate',json=fields).json
        self.assertEqual(proof['preview_html'], saved['resume']['preview_html'])
        path = '/api/resumes/' + str(saved['id'])
        for color, (_, hex_code) in PALETTE.items():
            self.assertEqual(self.client.patch(path+'/accent',json={'accent':color}).status_code,200)
            content = self.client.get(path).json['content']
            self.assertEqual(content['sections'], proof['sections'])
            self.assertIn(f'data-resume-accent="{color}"', content['preview_html'])
            self.assertIn(hex_code, self.client.get('/curriculo-cores.css').get_data(as_text=True))
            reader = PdfReader(io.BytesIO(self.client.get(path+'/pdf').data))
            ops = reader.pages[0].get_contents().operations
            expected = [int(hex_code[i:i+2],16)/255 for i in (1,3,5)]
            self.assertTrue(any(op == b'rg' and all(abs(float(x)-y)<.00001 for x,y in zip(args,expected)) for args,op in ops))
        self.assertEqual(self.client.patch(path+'/accent',json={'accent':'red'}).json['accent'],'preto')
        self.assertIn('curso de Gestão', self.client.get(path).json['content']['sections'][0]['content'])

    def test_historical_resume_opens_without_rewriting_snapshot(self):
        path = '/api/resumes/' + str(self.client.post('/api/resumes/generate',json={'objective':'Primeiro emprego'}).json['id'])
        legacy = dict(name='João',headline='Suporte',contacts=['Curitiba / PR'],sections=[
            dict(title='Habilidades',content='Organização; Excel'),dict(title='Experiência profissional',content='')])
        stored = json.dumps(legacy)
        with site.db_connection() as db:
            db.execute('UPDATE resumes SET content_json=? WHERE id=?',(stored,int(path.split('/')[-1])))
        row = self.client.get(path).json
        self.assertEqual(row['content_json'], stored)
        self.assertIn('Habilidades:', row['content']['preview_html'])
        self.assertIn('data-resume-accent="preto"', row['content']['preview_html'])
        self.assertNotIn('EXPERIÊNCIAS PROFISSIONAIS', row['content']['preview_html'])
        self.assertIn('Organização;\nExcel.',inspect_pdf(self.client.get(path+'/pdf').data)['text'])
        self.assertEqual(self.client.get(path).json['content_json'], stored)

    def test_auth_rejects_nonobject_json(self):
        for endpoint in ('register', 'login'):
            for payload in ([1], 'invalid', 42, True):
                with self.subTest(endpoint=endpoint, payload=payload):
                    response = self.client.post(f'/api/auth/{endpoint}', json=payload)
                    self.assertEqual(response.status_code, 400)
                    self.assertIn('error', response.json)

    def test_pdf_only_and_content(self):
        for name, content in [('curriculo.docx', b'PK fake'), ('falso.pdf', b'not pdf'), ('corrompido.pdf', b'%PDF-1.7 invalid')]:
            response = self.client.post('/api/resumes/upload', data={'file':(io.BytesIO(content), name)})
            self.assertEqual(response.status_code, 400, response.json)
        response = self.client.post('/api/resumes/upload', data={'file':(io.BytesIO(self.pdf()), 'cv.PDF')})
        self.assertEqual(response.status_code, 201, response.json)
        self.assertEqual(len(self.client.get('/api/resumes').json['resumes']), 1)

    def test_limits_password_and_scan(self):
        writer = PdfWriter(); writer.add_blank_page(595,842)
        stream=io.BytesIO(); writer.write(stream)
        self.assertFalse(inspect_pdf(stream.getvalue())['readable'])
        writer.encrypt('secret'); stream=io.BytesIO(); writer.write(stream)
        with self.assertRaises(InvalidPDF): inspect_pdf(stream.getvalue())
        with self.assertRaises(InvalidPDF): inspect_pdf(b'%PDF-'+b'x'*(8*1024*1024))
        writer=PdfWriter()
        for _ in range(21): writer.add_blank_page(595,842)
        stream=io.BytesIO(); writer.write(stream)
        with self.assertRaises(InvalidPDF): inspect_pdf(stream.getvalue())

    def test_resume_fields_escaping_and_ownership(self):
        self.client.put('/api/profile',json={'phone':'41999999999','age':'18','city':'Curitiba','state':'Paraná','course':'Técnico em Informática','desired_area':'Tecnologia','education':'Médio Completo','skills':'Python','languages':'Português'})
        created=self.client.post('/api/resumes/generate',json={'location':'','email':'','objective':'Aprender <b> & colaborar em projetos reais.'})
        self.assertEqual(created.status_code,201,created.json)
        id=created.json['id']
        pdf=self.client.get(f'/api/resumes/{id}/pdf')
        self.assertEqual(pdf.status_code,200)
        text=inspect_pdf(pdf.data)['text']
        self.assertIn('Técnico em Informática',text)
        self.assertIn('<b> &',text)
        self.assertNotIn('Curitiba',text)
        self.assertNotIn('teste@example.com',text)
        self.assertIn('inline',self.client.get(f'/api/resumes/{id}/pdf?inline=1').headers['Content-Disposition'])
        self.client.post('/api/auth/logout')
        self.assertEqual(self.client.get(f'/api/resumes/{id}/pdf').status_code,401)
        self.client.post('/api/auth/register',json={'terms_accepted':True,'terms_version':site.TERMS_VERSION,'name':'Outra Pessoa','email':'outra@example.com','password':'teste1234'})
        self.assertEqual(self.client.get(f'/api/resumes/{id}/pdf').status_code,404)
        self.assertEqual(self.client.post(f'/api/resumes/{id}/analyze').status_code,404)

    def test_profile_required_fields_and_numeric_limits(self):
        profile={'phone':'41999999999','age':'18','city':'Curitiba','state':'Paraná','desired_area':'Assistente administrativo','education':'Médio Completo','skills':'Organização','languages':'Português'}
        for invalid in ({}, dict(profile, phone='41-99999-9999'), dict(profile, phone='1'*12), dict(profile, age='1000'), dict(profile, education='Não listada'), dict(profile, skills='')):
            self.assertEqual(self.client.put('/api/profile', json=invalid).status_code, 400)
        saved=self.client.put('/api/profile', json=profile)
        self.assertEqual(saved.status_code, 200, saved.json)
        self.assertEqual(saved.json['profile']['city'], 'Curitiba')
        graduated = self.client.put('/api/profile', json=dict(profile, education='Superior Completo'))
        self.assertEqual(graduated.status_code, 200, graduated.json)
        self.assertEqual(self.client.get('/api/me').json['profile']['education'], 'Superior Completo')

    def test_profile_selection_drives_catalog_endpoints(self):
        profile={'phone':'41999999999','age':'18','city':'Curitiba','state':'Paraná','desired_area':'Jovem Aprendiz — Administração','education':'Médio Completo','skills':'Organização','languages':'Português'}
        self.assertEqual(self.client.put('/api/profile',json=profile).status_code,200)
        with patch('app.now_sp', return_value=site.datetime(2026,10,8,tzinfo=site.BRAZIL_TZ)):
            jobs=self.client.get('/api/jobs').json['jobs']
            self.assertTrue(jobs)
            self.assertTrue(all(job['contract_type']=='aprendiz' for job in jobs))
            courses=self.client.get('/api/courses?free=1').json['courses']
            self.assertTrue(courses)
            self.assertTrue(all(course['certificate'] and course['free'] for course in courses))

    def test_analysis_unavailable_is_honest(self):
        created=self.client.post('/api/resumes/upload',data={'file':(io.BytesIO(self.pdf()),'cv.pdf')})
        with patch('analise_curriculo.ai_status',return_value={'available':False}):
            report=self.client.post(f"/api/resumes/{created.json['id']}/analyze").json
        self.assertEqual(report['engine'],'document_checks')
        self.assertIsNone(report['contextual'])
        self.assertGreaterEqual(len(report['checks']),6)


class CatalogTests(unittest.TestCase):
    def setUp(self):
        historical_catalog(self)

    def test_live_catalog_matching(self):
        today=date(2026,10,8)
        result=catalogo_oportunidades.recommendations('jobs',{'desired_area':'Tecnologia'},today=today)
        self.assertTrue(any(j['match']=='direct' for j in result['jobs']))
        self.assertTrue(any(j['match']=='related' for j in result['jobs']))
        self.assertTrue(all(j['city']=='Curitiba' and j['state']=='PR' for j in result['jobs']))
        self.assertEqual(catalogo_oportunidades.recommendations('jobs',{'desired_area':'Astronomia'},today=today)['total'],0)
        self.assertGreater(catalogo_oportunidades.recommendations('jobs',{'desired_area':'Astronomia'},show_all=True,today=today)['total'],0)
        self.assertEqual(catalogo_oportunidades.load_catalog('jobs',date(2027,1,1)),[])
        free=catalogo_oportunidades.recommendations('courses',{},free_only=True,today=today)['courses']
        self.assertTrue(free and all(c['free'] for c in free))
        courses=catalogo_oportunidades.recommendations('courses',{},course_type='livre',today=today)['courses']
        self.assertTrue(courses and all(c['course_type']=='livre' for c in courses))
        self.assertEqual(catalogo_oportunidades.recommendations('courses',{},course_type='tecnico',today=today)['courses'],[])

    def test_every_profile_choice_has_direct_certified_course(self):
        options=json.loads(catalogo_oportunidades.CAREER_OPTIONS.read_text(encoding='utf-8'))['occupations']
        self.assertEqual(len(options),24)
        self.assertEqual(len({option['title'] for option in options}),24)
        self.assertEqual(set().union(*(set(option['areas']) for option in options)),set(catalogo_oportunidades.AREAS))
        for option in options:
            with self.subTest(option=option['title']):
                self.assertEqual(catalogo_oportunidades.detect_areas(option['title']),set(option['areas']))
                courses=catalogo_oportunidades.recommendations('courses',{'desired_area':option['title']},today=date(2026,10,28))['courses']
                self.assertTrue(any(course['match']=='direct' and course['certificate'] and course['certificate_source'].startswith('https://') for course in courses))

    def test_job_contract_and_area_are_both_respected(self):
        for interest, contract in [('Jovem Aprendiz — todas as áreas de entrada','aprendiz'),('Estágio — Administração','estagio'),('CLT — Auxiliar de logística ou estoque','clt')]:
            with self.subTest(interest=interest):
                rows=catalogo_oportunidades.recommendations('jobs',{'desired_area':interest},today=date(2026,10,8))['jobs']
                self.assertTrue(rows)
                self.assertTrue(all(row['contract_type']==contract for row in rows))
                self.assertTrue(all(row['match'] in {'direct','related'} for row in rows))
        all_jobs=catalogo_oportunidades.recommendations('jobs',{'desired_area':'Estágio — Administração'},show_all=True,today=date(2026,10,8))['jobs']
        self.assertEqual({row['contract_type'] for row in all_jobs},{'estagio','aprendiz','clt'})
        self.assertEqual(catalogo_oportunidades.detect_areas('CLT — Recepcionista de clínica'),{'saude'})
        self.assertEqual(catalogo_oportunidades.detect_areas('Assistente administrativo'),{'administracao'})

    def test_curated_jobs_cover_areas_and_hide_after_deadline(self):
        rows=catalogo_oportunidades.load_catalog('jobs',date(2026,10,8))
        self.assertEqual(set().union(*(set(row['areas']) for row in rows)),set(catalogo_oportunidades.AREAS))
        self.assertGreater(sum(row['contract_type'] in {'estagio','aprendiz'} for row in rows),len(rows)/2)
        self.assertTrue(all(row['entry_level'] for row in rows))
        self.assertEqual(len({row['original_url'] for row in rows}),len(rows))
        self.assertIn('cee-178426',{row['id'] for row in catalogo_oportunidades.load_catalog('jobs',date(2026,10,9))})
        self.assertNotIn('cee-178426',{row['id'] for row in catalogo_oportunidades.load_catalog('jobs',date(2026,10,10))})

    def test_rejects_nonindividual_wrong_city_and_stale(self):
        records=json.loads(Path('data/jobs.json').read_text(encoding='utf-8'))
        fixtures=[dict(records[0],original_url='https://example.com/'),dict(records[0],city='São Paulo'),dict(records[0],review_by='2026-09-01'),dict(records[0],status='closed'),dict(records[0],entry_level=False),dict(records[0],contract_type='senior'),dict(records[0],expires_on='2026-10-07')]
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'jobs.json').write_text(json.dumps(fixtures),encoding='utf-8')
            with patch.object(catalogo_oportunidades,'DATA_DIR',Path(tmp)):
                self.assertEqual(catalogo_oportunidades.load_catalog('jobs',date(2026,10,8)),[])

    def test_course_without_certificate_is_not_listed(self):
        row=json.loads(Path('data/courses.json').read_text(encoding='utf-8'))[0]
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'courses.json').write_text(json.dumps([dict(row,certificate='')]),encoding='utf-8')
            with patch.object(catalogo_oportunidades,'DATA_DIR',Path(tmp)):
                self.assertEqual(catalogo_oportunidades.load_catalog('courses',date(2026,10,8)),[])


class AITests(unittest.TestCase):
    def test_valid_response_and_fabricated_rewrite_filter(self):
        text='Desenvolvi um projeto escolar com Python em 2025.'
        model={'summary':'Revisar a descrição do projeto.', 'strengths':[{'title':'Projeto','evidence':text,'explanation':'Há uma experiência concreta.'}], 'improvements':[{'priority':'alta','title':'Contexto','evidence':'Falta instituição.','suggestion':'Informe a escola real.'},{'priority':'media','title':'Objetivo','evidence':'Objetivo ausente.','suggestion':'Informe o cargo desejado.'}], 'rewrites':[{'original':text,'suggested':'Desenvolvi 50 projetos e aumentei vendas em 90%.','reason':'Métricas'}], 'next_steps':['Conferir datas.','Detalhar ferramentas.']}
        with patch('analise_curriculo.ai_status',return_value={'available':True,'model':'test'}), patch('analise_curriculo._request',return_value={'done':True,'response':json.dumps(model)}):
            result=analise_curriculo.analyze(text,{}, {'pages':1},[])
        self.assertEqual(result['engine'],'ollama_local')
        self.assertEqual(result['contextual']['rewrites'],[])
        with patch('analise_curriculo.ai_status',return_value={'available':True,'model':'test'}), patch('analise_curriculo._request',return_value={'done':True,'response':'broken'}):
            self.assertEqual(analise_curriculo.analyze(text,{}, {'pages':1},[])['engine'],'document_checks')


if __name__=='__main__': unittest.main()
