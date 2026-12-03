/* O painel usa somente os metadados permitidos pelo backend. */
(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  const results = $('#admin-results'), toolbar = $('#admin-toolbar'), message = $('#admin-message');
  const csrf = $('meta[name=csrf-token]').content;
  const titles = {overview:'Visão geral',users:'Usuários',resumes:'Currículos',jobs:'Vagas',courses:'Cursos',system:'Sistema',activities:'Atividades',account:'Conta'};
  const areaOptions = {tecnologia:'Tecnologia',administracao:'Administração',financeiro:'Finanças e contabilidade',comercial:'Comércio e atendimento',marketing:'Marketing e Comunicação',logistica:'Logística',rh:'Recursos humanos',industria:'Indústria e Engenharia',saude:'Saúde',educacao:'Educação e Pedagogia'};
  const contractLabels = {aprendiz:'Jovem Aprendiz', estagio:'Estágio', clt:'CLT de entrada'};
  const jobOrigins = {jooble:'Jooble', admin:'Admin', archive:'Acervo manual'};
  const resumeKinds = {uploaded:'PDF enviado', generated:'Gerado pelo site'};
  const validityLabels = {current:'Dentro da validade', expired:'Prazo vencido', review_due:'Revisão vencida', closed:'Encerrada na fonte', invalid:'Dados inválidos'};
  const visibilityLabels = {visible:'Visível', hidden:'Oculta', removed:'Removida'};
  const number = new Intl.NumberFormat('pt-BR');
  let current = 'overview', onSave = null, serial = 0, listSerial = 0;
  let activeQuery = new URLSearchParams();
  function element(tag, text, attrs = {}) {
    const el = document.createElement(tag);
    if (text !== null && text !== undefined) el.textContent = String(text);
    for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,value);
    return el;
  }
  function button(text, handler, className = '') {
    const el = element('button',text,{type:'button',class:className});
    el.addEventListener('click', async () => {
      el.disabled = true;
      try { await handler(); } catch (error) { message.textContent = error.message; }
      finally { el.disabled = false; }
    });
    return el;
  }
  async function api(path, data, method = 'POST') {
    const response = await fetch(path, {method:data === undefined ? 'GET' : method, credentials:'same-origin',
      headers:{'X-Requested-With':'FirstJob','X-CSRF-Token':csrf,'Content-Type':'application/json'},
      body:data === undefined ? undefined : JSON.stringify(data)});
    let result;
    try { result = await response.json(); } catch { throw new Error('Não foi possível concluir a solicitação.'); }
    if (!response.ok) {
      if (response.status === 401) { results.replaceChildren(); toolbar.replaceChildren(); }
      throw new Error(response.status === 401 ? 'Sessão expirada. Volte à página inicial para entrar novamente.' : result.error || 'Solicitação inválida.');
    }
    return result;
  }
  function date(value) {
    if (!value) return 'Não registrado';
    if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value)) return value.split('-').reverse().join('/');
    const timestamp = new Date(value);
    return Number.isNaN(timestamp.getTime()) ? 'Não registrado' : timestamp.toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'});
  }
  const bytes = value => value == null ? 'Não disponível' : (value/1024).toLocaleString('pt-BR',{maximumFractionDigits:1}) + ' KB';
  function table(headers, rows, destination = results) {
    if (!rows.length) { destination.append(element('p','Nenhum registro encontrado.',{class:'admin-empty'})); return; }
    const wrapper = element('div',null,{class:'admin-table-wrap',tabindex:'0','aria-label':'Tabela com rolagem horizontal'});
    const table = element('table',null,{class:'admin-table'}), head = element('thead'), tr = element('tr');
    for (const title of headers) tr.append(element('th',title,{scope:'col'}));
    head.append(tr); table.append(head);
    const body = element('tbody');
    for (const cells of rows) {
      const row = element('tr');
      for (const value of cells) { const td = element('td'); td.append(value instanceof Node ? value : document.createTextNode(value == null ? 'Não registrado' : String(value))); row.append(td); }
      body.append(row);
    }
    table.append(body); wrapper.append(table); destination.append(wrapper);
  }
  function field(name, label, options = {}) {
    const wrapper = element('label',label);
    let input;
    if (options.choices) {
      input = element('select',null,{name});
      if (!options.multiple && options.required !== false) input.append(element('option','Selecione',{value:''}));
      for (const [value,title] of Object.entries(options.choices)) input.append(element('option',title,{value}));
      if (options.multiple) { input.multiple = true; input.size = 6; }
    } else { input = element(options.textarea ? 'textarea' : 'input',null,{name}); }
    if (!options.choices && !options.textarea) input.type = options.type || 'text';
    if (options.max) input.maxLength = options.max;
    if (options.min) input.minLength = options.min;
    input.required = options.required !== false;
    if (options.multiple) for (const option of input.options) option.selected = (options.value || []).includes(option.value);
    else input.value = options.value ?? '';
    if (options.type === 'password') input.autocomplete = name === 'current_password' ? 'current-password' : 'new-password';
    wrapper.append(input);
    return wrapper;
  }
  function filters(fields, submit) {
    const form = element('form');
    for (const item of fields) form.append(item);
    form.append(element('button','Filtrar',{type:'submit',class:'button button--primary'}));
    form.addEventListener('submit', event => { event.preventDefault(); submit(new URLSearchParams(new FormData(form))).catch(error => { message.textContent = error.message; }); });
    toolbar.append(form);
  }
  function openEditor(title, fields, save) {
    $('#admin-edit-title').textContent = title;
    $('#admin-edit-error').textContent = '';
    $('#admin-edit-fields').replaceChildren(...fields);
    onSave = save;
    $('#admin-edit-dialog').showModal();
  }
  $('#admin-edit-close').addEventListener('click',() => $('#admin-edit-dialog').close());
  $('#admin-edit-form').addEventListener('submit',async event => {
    event.preventDefault();
    const submit = event.target.querySelector('[type=submit]'); submit.disabled = true;
    try { await onSave(new FormData(event.target)); $('#admin-edit-dialog').close(); await navigate(current, activeQuery); message.textContent = 'Operação concluída.'; }
    catch(error) { $('#admin-edit-error').textContent = error.message; }
    finally { submit.disabled = false; }
  });
  $('#admin-edit-dialog').addEventListener('keydown',event => {
    if (event.key !== 'Tab') return;
    const items = [...event.currentTarget.querySelectorAll('input,select,textarea,button')].filter(el=>!el.disabled);
    const first = items[0],last = items[items.length-1];
    if (event.shiftKey && document.activeElement===first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement===last) { event.preventDefault(); first.focus(); }
  });
  function actions(items) { const el = element('div',null,{class:'admin-actions'}); el.append(...items); return el; }
  async function users(query = new URLSearchParams()) {
    const request = ++listSerial;
    const data = await api('/admin-api/users?' + query);
    if (current !== 'users' || request !== listSerial) return;
    activeQuery = query;
    results.replaceChildren();
    results.append(element('p','Resultados nesta busca: ' + number.format(data.items.length),{class:'admin-note'}));
    table(['Nome','E-mail','Cadastro','Último acesso','Status','Perfil','Currículos','Ações'],data.items.map(user=>[
      user.name,user.email,date(user.created_at),date(user.last_login_at),user.status==='active'?'Ativo':'Desativado',user.completion+'%',user.resume_count,
      actions([button(user.status==='active'?'Desativar':'Reativar',async()=>{
        await api(`/admin-api/users/${user.id}/${user.status==='active'?'deactivate':'reactivate'}`,{}); await users(query);
      }), ...(user.status==='deactivated'?[button('Apagar de vez',()=>openEditor('Apagar conta definitivamente',[
        element('p','A conta e todos os seus currículos serão apagados. Esta ação é irreversível.'),
        field('confirmation',`Digite APAGAR ${user.id}`,{max:40})
      ],form=>api(`/admin-api/users/${user.id}/delete`,Object.fromEntries(form))))]:[])])
    ]));
  }
  function offerEditor(kind, row) {
    const v = row || {}, job = kind === 'jobs';
    const fields = [field('title','Título',{max:200,value:v.title}),
      field(job?'company':'institution',job?'Empresa':'Instituição',{max:200,value:v[job?'company':'institution']}),
      ...(job?[field('location','Local em Curitiba/PR',{max:200,value:v.location}),field('contract_type','Contrato',{choices:contractLabels,value:v.contract_type})]:[]),
      field('source','Fonte',{max:200,value:v.source}),field('original_url','Link HTTPS da oferta individual',{type:'url',max:2048,value:v.original_url}),
      ...(job ? [field('company_link','Destino do link',{choices:{no:'Portal externo ou não confirmado',yes:'Direto da empresa'},
        value:v.company_link === true ? 'yes' : 'no'})] : []),
      field('description','Resumo confirmado na fonte',{textarea:true,max:5000,value:v.description}),
      field('requirements','Requisitos confirmados (um por linha)',{textarea:true,max:15000,required:job,value:(v.requirements||[]).join('\n')}),
      field('areas','Áreas (Ctrl ou Command para selecionar mais de uma)',{choices:areaOptions,multiple:true,value:v.areas}),
      field('availability_evidence','Evidência de oferta/inscrição aberta',{textarea:true,max:2000,value:v.availability_evidence}),
      field('review_by','Revisar até',{type:'date',value:v.review_by}),field('expires_on','Prazo informado pela fonte (opcional)',{type:'date',required:false,value:v.expires_on}),
      ...(!job?[
        field('course_type','Tipo',{choices:{livre:'Livre',tecnico:'Técnico',graduacao:'Graduação'},value:v.course_type}),
        field('duration','Carga horária (opcional)',{max:100,required:false,value:v.duration}),
        field('access_evidence','Evidência de acesso completo gratuito',{textarea:true,max:1500,value:v.access_evidence}),
        field('certificate','Condições do certificado',{textarea:true,max:1500,value:v.certificate}),
        field('certificate_status','Custo do certificado',{choices:{free:'Gratuito',paid:'Pago',unknown:'Não informado'},value:v.certificate_status}),
        field('certificate_source','Link das condições do certificado',{type:'url',max:2048,required:false,value:v.certificate_source})
      ]:[]),element('p','Salvar registra sua conferência nesta data. Confira a oferta oficial; não prorrogue uma data sem verificar a fonte.',{class:'admin-note'})];
    openEditor(row?'Editar oferta manual':'Adicionar oferta manual',fields,form=>{
      const payload = Object.fromEntries(form);
      if (job) payload.company_link = payload.company_link === 'yes';
      payload.areas = form.getAll('areas');
      payload.requirements = payload.requirements.split('\n').map(v=>v.trim()).filter(Boolean);
      if (row) payload.action = 'edit';
      return api('/admin-api/catalog/' + kind + (row?'/'+row.admin_id:''),payload,row?'PATCH':'POST');
    });
  }
  async function catalog(kind,query = new URLSearchParams()) {
    const request = ++listSerial;
    const data = await api('/admin-api/catalog/' + kind + '?' + query);
    if (current !== kind || request !== listSerial) return;
    activeQuery = query;
    results.replaceChildren();
    results.append(element('p',number.format(data.items.length) + (data.items.length === 1 ? ' registro' : ' registros'),{class:'admin-note'}));
    table(['Título',kind === 'jobs' ? 'Empresa' : 'Instituição',kind === 'jobs' ? 'Origem e publicação' : 'Fonte','Visibilidade','Validade','Verificação','Prazo e revisão','Ações'],data.items.map(row=>{
      const link = element('a', row.job_origin === 'jooble' ? 'Ver vaga no Jooble' : 'Consultar fonte',
        {target:'_blank',rel:'noopener noreferrer'});
      try {
        const url = new URL(row.original_url);
        if (['http:', 'https:'].includes(url.protocol) && !url.username && !url.password) link.href = url.href;
      } catch {}
      const controls = [];
      if (!row.is_removed) {
        if (row.origin==='manual') controls.push(button('Editar',()=>offerEditor(kind,row)));
        controls.push(button(row.is_hidden?'Reexibir':'Ocultar',async()=>{ await api(`/admin-api/catalog/${kind}/${row.admin_id}`,{action:row.is_hidden?'show':'hide'},'PATCH'); await catalog(kind,query); }));
        controls.push(button('Remover',async()=>{
          if (!window.confirm('Remover esta oferta do catálogo? A importação não a reativará.')) return;
          await api(`/admin-api/catalog/${kind}/${row.admin_id}`,{action:'remove'},'PATCH'); await catalog(kind,query);
        }));
      }
      const visibility = row.is_removed ? 'Removida' : row.is_hidden ? 'Oculta' : row.public_visible ? 'Visível' : 'Sem exibição';
      const source = element('div',null,{class:'admin-cell-stack'});
      if (kind === 'jobs') {
        source.append(element('strong',jobOrigins[row.job_origin] || 'Automática'));
        const publisher = row.job_origin === 'jooble' ? row.publisher : row.source;
        if (publisher) source.append(element('span','Publicada em: ' + publisher));
      } else {
        source.append(element('span',row.source || (row.origin === 'auto' ? 'Automática' : 'Manual')));
      }
      if (link.hasAttribute('href')) source.append(link);
      const offer = element('div',null,{class:'admin-cell-stack'});
      offer.append(element('strong',row.title));
      if (kind === 'jobs' && Object.hasOwn(contractLabels,row.contract_type)) offer.append(element('span',contractLabels[row.contract_type]));
      const deadlines = element('div',null,{class:'admin-cell-stack'});
      deadlines.append(element('span',row.expires_on ? 'Inscrição até ' + date(row.expires_on) : 'Prazo não informado'),
        element('span',row.review_by ? 'Revisar até ' + date(row.review_by) : 'Revisão não informada'));
      return [
        offer, row.company || row.institution, source, visibility,
        validityLabels[row.validity] || 'Não informada',
        date(row.last_verified_at || row.checked_on),
        deadlines,
        controls.length ? actions(controls) : '—'
      ];
    }));
  }

  function overview(data) {
    const summary = element('div',null,{class:'admin-cards'});
    const users = data.users;
    const resumes = data.resumes;
    for (const [view, total, detail] of [
      ['users', users.total, 'Ativos: ' + number.format(users.active ?? 0) + ' · Perfis completos: ' + number.format(users.complete_profiles ?? 0)],
      ['resumes', (resumes.uploaded ?? 0) + (resumes.generated ?? 0), 'Enviados: ' + number.format(resumes.uploaded ?? 0) + ' · Gerados: ' + number.format(resumes.generated ?? 0)]
    ]) {
      const card = element('article',null,{class:'admin-metric'});
      card.append(element('h2',titles[view]),element('strong',number.format(total)),element('p',detail),
        button('Ver ' + titles[view].toLowerCase(),()=>navigate(view,undefined,true),'admin-inline-link'));
      summary.append(card);
    }

    const panel = element('section',null,{class:'admin-chart','aria-labelledby':'admin-chart-title'});
    const title = element('h2','Validade do catálogo',{id:'admin-chart-title'});
    const switcher = element('div',null,{class:'admin-chart-switch',role:'group','aria-label':'Catálogo'});
    const header = element('div',null,{class:'admin-chart-header'});
    header.append(title,switcher);
    const chart = element('div',null,{class:'admin-chart-rows'});
    const visibility = element('div',null,{class:'admin-visibility'});
    const catalogButtons = new Map();

    function draw(kind) {
      const counts = data.catalogs[kind];
      for (const [name, control] of catalogButtons) control.setAttribute('aria-pressed', String(name === kind));
      chart.replaceChildren();
      visibility.replaceChildren();
      if (!Object.keys(validityLabels).every(key => Number.isFinite(counts[key]))) {
        chart.append(element('p','As contagens por validade estão indisponíveis.'));
        return;
      }
      for (const [key, label] of Object.entries(validityLabels)) {
        const count = counts[key];
        const row = button('',()=>navigate(kind,new URLSearchParams({validity:key}),true),'admin-chart-row');
        row.setAttribute('aria-label',label + ' · ' + number.format(count) + ' · Abrir ' + titles[kind].toLowerCase());
        const meter = element('meter',null,{min:0,max:Math.max(counts.total,1),value:count,'aria-hidden':'true','data-validity':key});
        row.append(element('span',label),meter,element('strong',number.format(count)),element('span','→',{'aria-hidden':'true'}));
        chart.append(row);
      }
      const header = element('span','Visibilidade',{class:'admin-visibility-label'});
      visibility.append(header);
      for (const [key,label] of Object.entries(visibilityLabels)) {
        visibility.append(button(label + ' · ' + number.format(counts[key]),()=>navigate(kind,new URLSearchParams({visibility:key}),true),'admin-chip'));
      }
    }
    for (const kind of ['jobs','courses']) {
      const control = button(titles[kind],()=>draw(kind),'admin-chip');
      catalogButtons.set(kind,control);
      switcher.append(control);
    }
    draw('jobs');
    panel.append(header,element('p','Selecione uma situação para abrir a lista de ofertas. A validade inclui registros ocultos e removidos.',{class:'admin-note'}),chart,visibility);
    results.append(panel,summary);
  }

  function info(title, pairs) {
    const block = element('section',null,{class:'admin-info'}); block.append(element('h2',title));
    const dl = element('dl'); for (const [key,value] of pairs) dl.append(element('dt',key),element('dd',value));
    block.append(dl); results.append(block);
  }
  async function navigate(view, query = new URLSearchParams(), moveFocus = false) {
    const requestId = ++serial;
    listSerial++;
    current = view;
    activeQuery = query;
    document.querySelectorAll('[data-view]').forEach(button=>{ button.disabled=true; });
    $('#admin-title').textContent = titles[view];
    if (moveFocus) $('#admin-title').focus();
    for (const button of document.querySelectorAll('[data-view]')) button.setAttribute('aria-current',button.dataset.view===view?'page':'false');
    toolbar.replaceChildren(); results.replaceChildren(); message.textContent = 'Carregando…';
    try {
      if (view === 'users') {
        filters([field('q','Nome ou e-mail',{required:false,max:120,value:query.get('q')}),
          field('status','Status',{required:false,choices:{'':'Todos',active:'Ativo',deactivated:'Desativado'},value:query.get('status')})],users);
        await users(query);
      }
      if (view === 'jobs' || view === 'courses') {
        filters([
          field('q','Título, ' + (view === 'jobs' ? 'empresa' : 'instituição') + ' ou fonte',{required:false,max:120,value:query.get('q')}),
          field('validity','Validade',{required:false,choices:{'':'Todas',outdated:'Fora da validade',...validityLabels},value:query.get('validity')}),
          field('visibility','Visibilidade',{required:false,choices:{'':'Todas',...visibilityLabels},value:query.get('visibility')}),
          field('area','Área',{required:false,choices:{'':'Todas',...areaOptions},value:query.get('area')}),
          ...(view === 'jobs' ? [field('contract_type','Contrato',{required:false,choices:{'':'Todos',...contractLabels},value:query.get('contract_type')})] : []),
          field('origin','Origem',{required:false,choices:view === 'jobs' ? {'':'Todas',...jobOrigins} : {'':'Todas',auto:'Automática',manual:'Manual'},value:query.get('origin')})
        ],q=>catalog(view,q));
        toolbar.append(button('Adicionar manual',()=>offerEditor(view),'button admin-secondary'));
        await catalog(view,query);
      }
      if (view==='resumes') {
        filters([field('kind','Tipo de currículo',{required:false,choices:{'':'Todos',...resumeKinds},value:query.get('kind')})],
          next=>navigate(view,next));
        const data = await api('/admin-api/resumes?' + query);
        results.append(element('p','Até ' + data.limit + ' currículos por busca, dos mais recentes aos mais antigos.',{class:'admin-note'}));
        table(['Pessoa','Tipo','Data','Ação'],data.items.map(row=>[row.owner,resumeKinds[row.kind],date(row.created_at),button('Excluir',async()=>{
          if (!window.confirm('Excluir definitivamente este currículo?')) return;
          await api('/admin-api/resumes/'+row.id,{},'DELETE');
          if (current === view) await navigate(view,activeQuery);
        })]));
      }
      if (view === 'overview') overview(await api('/admin-api/overview'));
      if (view==='system') {
        const data = await api('/admin-api/system');
        for (const kind of ['jobs','courses']) {
          const state = data.updates[kind], last = state.last_attempt;
          info('Atualização de '+titles[kind].toLowerCase(),[['Última tentativa',date(last?.last_attempt_at)],['Resultado',last?.sync_status||'Nunca registrada'],['Mensagem',last?.message||'Nenhuma execução registrada'],['Última verificação bem-sucedida',date(state.last_success_at)]]);
        }
        results.append(element('p',data.scheduling,{class:'admin-note'}));
        const storage = element('details',null,{class:'admin-info'});
        storage.append(element('summary','Armazenamento do site'));
        table(['Recurso','Tamanho'],[['Banco principal',bytes(data.database_bytes)],
          ['Banco administrativo',bytes(data.admin_database_bytes)],['Banco do catálogo',bytes(data.catalog_database_bytes)],
          ['Uploads',bytes(data.uploads_bytes)]],storage);
        results.append(storage);
      }
      if (view==='activities') {
        const data = await api('/admin-api/activities');
        const activity = element('section',null,{class:'admin-info'});
        activity.append(element('h2','Ações registradas'));
        table(['Data','Ação','Alvo','Detalhes'],data.items.map(row=>[date(row.created_at),row.action,row.target_type+' '+row.target_id,row.details]),activity);
        const attempts = element('details',null,{class:'admin-info'});
        attempts.append(element('summary','Tentativas de acesso'));
        table(['Data','IP','Etapa','Resultado'],data.attempts.map(row=>[date(row.created_at*1000),row.ip,row.kind,row.success?'Aceita':'Negada']),attempts);
        results.append(activity,attempts);
      }
      if (view==='account') {
        const credentials = element('section',null,{class:'admin-info'});
        credentials.append(element('h2','Credenciais administrativas'),
          element('p','Alterar a senha ou o PIN encerra as sessões administrativas.'));
        credentials.append(button('Trocar senha ou PIN',()=>openEditor('Atualizar credenciais',[
          field('current_password','Senha atual',{type:'password',max:256}),field('new_password','Nova senha (12 a 256 caracteres; opcional)',{type:'password',min:12,max:256,required:false}),field('new_pin','Novo PIN (6 dígitos; opcional)',{type:'password',min:6,max:6,required:false})
        ],async form=>{ await api('/admin-api/account',Object.fromEntries(form)); window.location.assign('/'); }),'button button--primary'));
        results.append(credentials);
      }
      if (requestId===serial) message.textContent = '';
    } catch(error) { message.textContent = error.message; }
    finally { document.querySelectorAll('[data-view]').forEach(button=>{ button.disabled=false; }); }
  }
  document.querySelectorAll('[data-view]').forEach(button=>button.addEventListener('click',()=>navigate(button.dataset.view)));
  $('#admin-logout').addEventListener('click',async()=>{ try { await api('/admin-api/logout',{}); window.location.assign('/'); } catch(error) { message.textContent = error.message; } });
  navigate('overview');
})();
