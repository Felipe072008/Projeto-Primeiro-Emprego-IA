"""Regressões do catálogo revisado e do perfil de Administração; sem rede e sem usuários reais."""
import json
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import app as site
import catalogo_oportunidades as catalog
from fontes_catalogo import sources
import test_aplicacao

ROOT = Path(__file__).resolve().parents[1]
REVIEW = json.loads((ROOT/'docs/catalogo/revisao-vagas-2026-11-09.json').read_text(encoding='utf-8'))
TODAY = date.fromisoformat(REVIEW['reviewed_at'][:10])


class RevisedCatalogTests(unittest.TestCase):
    def setUp(self):
        test_aplicacao.SiteTests.setUp(self)
        self.catalog_patch.stop()  # Estes cenários exercitam os arquivos atuais, não o acervo de outubro.

    def test_only_open_reviewed_records_are_exposed_and_archive_is_preserved(self):
        archive = json.loads((ROOT/'data/historico/catalogo-antes-revisao-2026-11-09.json').read_text(encoding='utf-8'))
        self.assertEqual(len(archive['jobs']),17)
        records = json.loads((ROOT/'data/jobs.json').read_text(encoding='utf-8'))
        self.assertTrue({r['id'] for r in archive['jobs']} <= {r['id'] for r in records})
        visible = catalog.load_catalog('jobs',TODAY)
        self.assertEqual(len(visible), REVIEW['published_total'])
        self.assertEqual({r['contract_type'] for r in visible},{'aprendiz','estagio','clt'})
        reviewed_open = {r['id'] for r in REVIEW['items'] if r['result'] in {'open','open_new'}}
        self.assertEqual({r['id'] for r in visible},reviewed_open)
        for row in visible:
            self.assertEqual(row['availability_status'],'open')
            self.assertEqual((row['city'],row['state']),('Curitiba','PR'))
            self.assertTrue(row['availability_evidence'])
            self.assertTrue(row['last_verified_at'])
        for row in records:
            if row['id'] not in reviewed_open:
                before = next(r for r in archive['jobs'] if r['id']==row['id'])
                self.assertEqual(row['checked_on'],before['checked_on'])
                self.assertEqual(row['review_by'],before['review_by'])

    def test_administration_courses_and_area_change_use_saved_profile(self):
        results=[]
        with patch('app.now_sp',return_value=site.datetime.combine(TODAY,site.datetime.min.time(),tzinfo=site.BRAZIL_TZ)):
            for label, area in [('Administração','administracao'),('Tecnologia','tecnologia')]:
                goals=self.client.get('/api/me').json['profile']['sections']['goals']
                goals.update(desired_area=label,sector=label,target_role='',secondary_areas=[],contracts=[])
                response=self.client.patch('/api/profile/goals',json=goals)
                self.assertEqual(response.status_code,200,response.json)
                response=self.client.get('/api/courses')
                self.assertEqual(response.status_code,200)
                data=response.json
                self.assertEqual(data['recognized_areas'],[label])
                self.assertEqual(data['interest'],label)
                self.assertTrue(data['personalized'])
                self.assertGreater(data['total'],0)
                self.assertTrue(all(set(c['areas']) & ({area} | catalog.RELATED[area]) for c in data['courses']))
                results.append({c['id'] for c in data['courses']})
        self.assertNotEqual(*results)

    def test_course_filter_includes_all_valid_courses_in_each_area_and_related_areas(self):
        instant = site.datetime(2026,12,3,12,tzinfo=site.BRAZIL_TZ)
        available = catalog.load_catalog('courses', instant.date())
        with patch('app.now_sp', return_value=instant):
            for area, (label, _) in catalog.AREAS.items():
                with self.subTest(area=label):
                    goals = self.client.get('/api/me').json['profile']['sections']['goals']
                    goals.update(desired_area=label, sector=label,
                                 target_role='Suporte de TI' if area == 'tecnologia' else '',
                                 objective='Quero estudar Python.', secondary_areas=[], contracts=[])
                    self.assertEqual(self.client.patch('/api/profile/goals', json=goals).status_code, 200)
                    response = self.client.get('/api/courses?all=0')
                    matching = response.json['courses']
                    expected = {row['id'] for row in available
                                if set(row['areas']) & ({area} | catalog.RELATED[area])}
                    self.assertEqual({row['id'] for row in matching}, expected)
                    self.assertEqual({row['id'] for row in matching if row['match']=='direct'},
                                     {row['id'] for row in available if area in row['areas']})

    def test_explicit_course_area_overrides_profile_and_combines_with_certificate_filter(self):
        goals = self.client.get('/api/me').json['profile']['sections']['goals']
        goals.update(desired_area='Tecnologia', sector='Tecnologia')
        self.assertEqual(self.client.patch('/api/profile/goals', json=goals).status_code, 200)
        instant = site.datetime(2026,12,3,12,tzinfo=site.BRAZIL_TZ)
        with patch('app.now_sp', return_value=instant):
            for scope in ('0', '1'):
                data = self.client.get('/api/courses?area=financeiro&all='+scope).json
                self.assertEqual(data['selected_area'], 'Finanças e contabilidade')
                self.assertEqual(data['interest'], 'Tecnologia')
                self.assertFalse(data['personalized'])
                expected = {r['id'] for r in catalog.load_catalog('courses', instant.date()) if 'financeiro' in r['areas']}
                self.assertEqual({r['id'] for r in data['courses']}, expected)
            paid = self.client.get('/api/courses?area=financeiro&certificate_paid=1').json
            self.assertEqual(paid['total'], 0)
            self.assertEqual(self.client.get('/api/courses?area=invalida').status_code, 400)

    def test_researched_courses_and_certificate_filters(self):
        checked = date(2026, 12, 3)
        records = json.loads((ROOT/'data/courses.json').read_text(encoding='utf-8'))
        new = [row for row in records if row.get('checked_on') == checked.isoformat()
               and row.get('source_id') in {'cursa','kultivi','prime_cursos'}]
        self.assertEqual(len(new), 27)
        self.assertEqual({area for row in new for area in row['areas']}, set(catalog.AREAS))
        self.assertEqual(len({catalog.canonical_url(row['original_url']) for row in records}), len(records))
        self.assertTrue(all(catalog.valid_record(row, 'courses', checked) and row['free'] for row in new))
        self.assertEqual({p['id'] for p in sources('courses') if p['classification'] == 'official_link'}
                         & {'cursa','kultivi','prime_cursos'}, {'cursa','kultivi','prime_cursos'})
        with patch('app.now_sp', return_value=site.datetime(2026,12,3,12,tzinfo=site.BRAZIL_TZ)):
            paid = self.client.get('/api/courses?all=1&certificate_paid=1').json['courses']
            free = self.client.get('/api/courses?all=1&certificate_free=1').json['courses']
        ids = {row['id'] for row in new}
        self.assertEqual(len(ids & {row['id'] for row in paid}), 7)
        self.assertEqual(len(ids & {row['id'] for row in free}), 20)
        self.assertTrue(all(row['free'] and row['certificate_status'] == 'paid' for row in paid))

    def test_additional_research_courses_show_in_the_free_certificate_catalog(self):
        from collections import Counter
        with patch('app.now_sp', return_value=site.datetime(2026,12,3,12,tzinfo=site.BRAZIL_TZ)):
            response = self.client.get('/api/courses?all=1&certificate_free=1')
        self.assertEqual(response.status_code, 200)
        selected = [row for row in response.json['courses'] if row.get('checked_on') == '2026-12-03'
                    and row.get('source_id') in {'fundacao_bradesco','senai_sp','sebrae'}]
        self.assertEqual(Counter(row['source_id'] for row in selected),
                         {'fundacao_bradesco':5,'senai_sp':2,'sebrae':2})
        self.assertEqual(sum('Certificado de participação' in row['certificate'] for row in selected), 4)
        self.assertTrue(all(row['free'] and row['certificate_status'] == 'free' for row in selected))
        self.assertTrue(all(row['enrollment_status'] == 'unknown' for row in selected
                            if row['source_id'] == 'sebrae'))

    def test_previous_sources_remain_and_meu_emprego_is_not_configured(self):
        registered={s['id'] for s in sources()}
        self.assertTrue({'gupy','central_estagios_pr','destro','fundacao_bradesco','senai_sp',
                         'ciee_pr','infojobs','catho','indeed','aprenda_mais','sebrae',
                         'prime_cursos','coursera'} <= registered)
        self.assertNotIn('meu_emprego',registered)
        self.assertNotIn('evg', registered)
        self.assertFalse(any(r['id'].startswith('evg-') for r in catalog.load_catalog('courses', TODAY)))
        data=catalog.recommendations('jobs',{},show_all=True,today=TODAY)
        self.assertNotIn('meu_emprego',{s['id'] for s in data['sources']})
        self.assertEqual(data['catalog_status'],'available')


if __name__=='__main__':
    unittest.main()
