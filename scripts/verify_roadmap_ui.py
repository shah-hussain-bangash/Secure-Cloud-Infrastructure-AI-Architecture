"""Standalone sampled UI checks. Serves static assets with intentionally unavailable APIs."""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
from threading import Thread
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RESULTS = {}
CLIENT = None
LAB_TOKEN = ""
LAB_ADMIN_TOKEN = ""
LAB_VIEWER_TOKEN = ""
PROBE = r'''
const frame=document.querySelector('iframe');
frame.addEventListener('load',async()=>{
 const w=frame.contentWindow,d=frame.contentDocument,el=id=>d.getElementById(id),checks={};
 const check=(k,v)=>checks[k]=!!v;
 if(BEARER_MODE){
  for(let i=0;i<100&&el('access-session-form').hidden;i++)await new Promise(resolve=>setTimeout(resolve,50));
  el('access-token').value=TEST_TOKEN_VALUE;el('access-session-form').requestSubmit();
  for(let i=0;i<100&&!el('access-session-feedback').textContent.includes('verified');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('bearer_session_verified',el('access-session-feedback').textContent.includes('verified'));
  check('bearer_token_not_persisted',el('access-token').value===''&&w.localStorage.length===0&&w.sessionStorage.length===0);
  check('api_requires_bearer',(await w.fetch('/api/inventory')).status===401);
  const binding=(await (await w.fetch('/api/auth/config')).json()).workspace_binding_enforced;
  check('workspace_binding_flag_matches_session_ui',binding===WORKSPACE_MODE&&(!binding||el('access-mode').textContent.includes('Workspace token and database binding enforced')));
 }
 if(APPLICATION){
  for(let i=0;i<100&&el('health').dataset.state!=='available';i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('application_data_loaded',el('health').dataset.state==='available'&&el('assets-count').textContent!=='—');
 }
 const cards=()=>Array.from(d.querySelectorAll('.roadmap-card'));
 const search=v=>{el('roadmap-search').value=v;el('roadmap-search').dispatchEvent(new w.Event('input'));};
 const filter=v=>{el('roadmap-filter').value=v;el('roadmap-filter').dispatchEvent(new w.Event('change'));};
 check('all_phases',cards().length===30);
 check('unique_ids',new Set(Array.from(d.querySelectorAll('[id]'),n=>n.id)).size===d.querySelectorAll('[id]').length);
 check('local_links_resolve',Array.from(d.querySelectorAll('a[href^="#"]')).every(a=>d.getElementById(a.hash.slice(1))));
 filter('planned');check('planned_filter',cards().length===7&&cards().every(c=>c.dataset.status==='planned'));
 search('PostgreSQL');check('combined_search',cards().length===1&&cards()[0].textContent.includes('R04'));
 search('no-such-phase');check('empty_state',cards().length===0&&!!d.querySelector('.roadmap-empty'));
 el('roadmap-reset').click();check('reset_and_focus',cards().length===30&&d.activeElement===el('roadmap-search'));
 filter('blocked');check('blocked_filter',cards().length===1&&cards()[0].textContent.includes('R09'));
 filter('review');check('review_filter',cards().length===2);
 filter('documented');check('documented_filter',cards().length===20);
 el('roadmap-reset').click();
 let exported=null;w.URL.createObjectURL=blob=>{exported=blob;return 'blob:ui-test';};
 const originalClick=w.HTMLAnchorElement.prototype.click;
 w.HTMLAnchorElement.prototype.click=function(){};el('roadmap-export').click();
 w.HTMLAnchorElement.prototype.click=originalClick;
 const exportData=exported?JSON.parse(await exported.text()):{};
 check('full_export',exportData.phases?.length===30&&exportData.phases.filter(p=>p.status==='blocked').length===1);
 const nav=el('workspace-navigation');if(nav.hidden)el('navigation-toggle').click();
 el('navigation-search').value='development phases';el('navigation-search').dispatchEvent(new w.Event('input'));
 const shown=Array.from(nav.querySelectorAll('.nav-group a')).filter(a=>!a.hidden);
 check('module_search',shown.length===1&&shown[0].hash==='#development-roadmap');
 shown[0].click();check('navigation_destination',w.location.hash==='#development-roadmap'&&(w.innerWidth>850||nav.hidden));
 filter('review');const card=cards()[0];card.querySelector('summary').click();
 check('expand_details',card.open&&card.querySelector('dd').textContent.length>0);
 el('development-roadmap').scrollIntoView();
 const client=d.documentElement.clientWidth;
 const outside=Array.from(d.querySelectorAll('.roadmap-panel,.roadmap-metrics article,.roadmap-next,.roadmap-filters input,.roadmap-filters select,.roadmap-card')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);}).map(n=>n.id||n.className);
 check('responsive_geometry',w.innerWidth===WIDTH&&d.documentElement.scrollWidth<=client+1&&outside.length===0);
 const details={width:w.innerWidth,client,scroll:d.documentElement.scrollWidth,outside};
 if(IMPLEMENTATION){
  for(let i=0;i<100&&el('implementation-cards').children.length!==8;i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('implementation_cards',el('implementation-cards').children.length===8);
  const environment=(await (await w.securecloudRequest('/api/implementation-status')).json()).environment;
  check('environment_metadata_loaded',environment.available===true&&el('environment-versions').children.length===environment.packages.length+1);
  check('environment_python_row',el('environment-versions').firstChild.textContent.includes(environment.python.actual));
  check('environment_matches_api',environment.packages.every(item=>Array.from(el('environment-versions').children).some(row=>row.textContent.includes(item.name)&&row.textContent.includes(item.actual||'Not installed'))));
  check('environment_no_test_claim',el('environment-review').textContent.includes('does not install packages, run tests or check GitHub'));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('environment-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const comparison=exported?JSON.parse(await exported.text()):{};
  check('environment_export',comparison.available===true&&comparison.python?.actual===environment.python.actual&&comparison.tests_executed===false&&comparison.hosted_ci_verified===false);
  const originalRequest=w.securecloudRequest;
  w.securecloudRequest=(path,options)=>path==='/api/implementation-status'?Promise.reject(new Error('Generated unavailable response')):originalRequest(path,options);
  el('environment-refresh').click();
  for(let i=0;i<100&&!el('environment-status').textContent.includes('unavailable');i++)await new Promise(resolve=>setTimeout(resolve,25));
  check('environment_error_clears_export',el('environment-export').disabled&&el('environment-versions').textContent.includes('unavailable'));
  w.securecloudRequest=originalRequest;el('environment-refresh').click();
  for(let i=0;i<100&&el('environment-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,25));
  check('environment_refresh_recovers',!el('environment-export').disabled&&el('environment-versions').children.length===environment.packages.length+1);
  el('environment-review').scrollIntoView();
  const environmentOverflow=Array.from(d.querySelectorAll('#environment-review,#environment-refresh,#environment-export')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('environment_geometry',environmentOverflow.length===0&&d.documentElement.scrollWidth<=client+1);

  check('access_mode_explicit',BEARER_MODE?el('access-mode').textContent.includes('Bearer access enabled')&&!el('access-session-form').hidden:el('access-mode').textContent.includes('Fixture mode')&&el('access-session-form').hidden);
  check('implementation_navigation',Array.from(nav.querySelectorAll('a')).some(a=>a.hash==='#implementation'));
  const csv='participant_code,task_id,scenario_version,condition,order_in_pair,outcome,active_seconds,answer_correct,rework_count\nFICT1234,T1,SC-EVAL-V1,reference,1,completed,40,yes,0\nFICT1234,T1,SC-EVAL-V1,portal,2,completed,20,yes,0\n';
  const transfer=new w.DataTransfer();transfer.items.add(new w.File([csv],'generated-check.csv',{type:'text/csv'}));el('observation-file').files=transfer.files;
  el('observation-form').requestSubmit();
  for(let i=0;i<100&&!el('observation-result').textContent;i++)await new Promise(resolve=>setTimeout(resolve,50));
  let analysis={};try{analysis=JSON.parse(el('observation-result').textContent);}catch{}
  check('csv_analysis',analysis.paired_time?.median_reference_minus_portal_seconds===20);
  check('aggregate_privacy',!el('observation-result').textContent.includes('FICT1234')&&analysis.classification==='private_aggregate_not_approved_for_publication');
  check('input_cleared',el('observation-file').value==='');
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('observation-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const aggregate=exported?JSON.parse(await exported.text()):{};
  check('aggregate_export',aggregate.coverage?.recorded_attempts===2&&!JSON.stringify(aggregate).includes('FICT1234'));
  el('implementation').scrollIntoView();
  const overflow=Array.from(d.querySelectorAll('#implementation,.implementation-card,#access-token,#observation-file,#observation-plan,#observation-result')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('implementation_geometry',overflow.length===0&&d.documentElement.scrollWidth<=client+1);
  el('observation-clear').click();check('clear_private_analysis',el('observation-result').textContent===''&&el('observation-export').disabled);
 }
 if(WORKFLOW_AUDIT){
  for(let i=0;i<100&&el('audit-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  const initial=(await (await w.securecloudRequest('/api/workflow-audit')).json());
  check('audit_initial_page',initial.pagination.total===27&&el('audit-rows').children.length===25&&!el('audit-next').disabled);
  check('audit_no_free_text_or_subjects',!el('workflow-audit').textContent.includes('PRIVATE-AUDIT-NOTE')&&!JSON.stringify(initial).includes('generated-browser'));
  el('audit-next').click();for(let i=0;i<100&&!el('audit-status').textContent.startsWith('2 records');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('audit_next_page',el('audit-rows').children.length===2&&!el('audit-prev').disabled&&el('audit-next').disabled);
  el('audit-prev').click();for(let i=0;i<100&&!el('audit-status').textContent.startsWith('25 records');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('audit_previous_page',el('audit-rows').children.length===25&&el('audit-prev').disabled);
  const draft=(await (await w.securecloudRequest('/api/workflow-audit?kind=draft_created')).json()).records[0];
  el('audit-kind').value='draft_created';el('audit-case').value=draft.case_id;el('audit-form').requestSubmit();
  for(let i=0;i<100&&!el('audit-status').textContent.startsWith('1 records');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('audit_combined_filters',el('audit-rows').children.length===1&&el('audit-rows').textContent.includes(draft.case_id));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('audit-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const auditPage=exported?JSON.parse(await exported.text()):{};
  check('audit_page_export',auditPage.pagination?.returned===1&&auditPage.filters?.case_id===draft.case_id&&auditPage.free_text_included===false&&auditPage.human_identity_established===false);
  check('audit_export_scope_explicit',el('audit-feedback').textContent.includes('not a complete or immutable audit log'));
  const originalAuditRequest=w.securecloudRequest;
  w.securecloudRequest=(path,options)=>path.startsWith('/api/workflow-audit?')?Promise.reject(new Error('Generated audit outage')):originalAuditRequest(path,options);
  el('audit-reset').click();for(let i=0;i<100&&!el('audit-rows').textContent.includes('unavailable');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('audit_failure_clears_stale_export',el('audit-export').disabled&&el('audit-prev').disabled&&el('audit-next').disabled&&el('audit-rows').textContent.includes('unavailable'));
  w.securecloudRequest=originalAuditRequest;el('audit-reset').click();for(let i=0;i<100&&el('audit-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('audit_retry_and_reset',!el('audit-export').disabled&&el('audit-case').value===''&&el('audit-kind').value==='');
  el('workflow-audit').scrollIntoView();
  const auditOverflow=Array.from(d.querySelectorAll('#workflow-audit,#audit-kind,#audit-case,#audit-limit,#audit-export')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('audit_geometry',auditOverflow.length===0&&d.documentElement.scrollWidth<=client+1);
 }
 if(CASE_RETRY){
  const beforeCases=(await (await w.securecloudRequest('/api/cases')).json()).cases.length;
  const originalCaseRequest=w.securecloudRequest,requestKeys=[],receiptStatuses=[];let loseResponse=true;
  w.securecloudRequest=async(path,options)=>{
   const response=await originalCaseRequest(path,options);
   if(path==='/api/cases'&&options?.method==='POST'){
    requestKeys.push(options.headers['Idempotency-Key']);receiptStatuses.push(response.status);
    if(loseResponse){loseResponse=false;throw Error('Generated lost creation response');}
   }
   return response;
  };
  el('event-select').value='EVT-DEMO-02';el('note').value='Generated retry fixture '+WIDTH;el('case-form').requestSubmit();
  for(let i=0;i<100&&!el('feedback').textContent.includes('Generated lost creation response');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('retry_uncertain_result_retains_note',el('note').value==='Generated retry fixture '+WIDTH&&!el('case-form').querySelector('button').disabled);
  check('retry_server_committed_first_case',(await (await originalCaseRequest('/api/cases')).json()).cases.length===beforeCases+1);
  el('case-form').requestSubmit();
  for(let i=0;i<100&&el('note').value;i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('retry_reuses_opaque_key',requestKeys.length===2&&requestKeys[0]===requestKeys[1]&&/^[0-9a-f-]{36}$/.test(requestKeys[0]));
  check('retry_receipt_statuses',receiptStatuses[0]===201&&receiptStatuses[1]===200);
  check('retry_does_not_duplicate_case',(await (await originalCaseRequest('/api/cases')).json()).cases.length===beforeCases+1);
  check('retry_success_clears_note',el('note').value==='');
  for(let i=0;i<100&&el('case-form').querySelector('button').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  el('note').value='Generated second intent '+WIDTH;el('case-form').requestSubmit();
  for(let i=0;i<100&&el('note').value;i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('retry_new_intent_rotates_key',requestKeys.length===3&&requestKeys[2]!==requestKeys[1]&&receiptStatuses[2]===201);
  check('retry_distinct_case_created',(await (await originalCaseRequest('/api/cases')).json()).cases.length===beforeCases+2);
  check('retry_key_not_persisted',w.localStorage.length===0&&w.sessionStorage.length===0);
  w.securecloudRequest=originalCaseRequest;
 }
 if(RECOVERY){
  const before=await (await w.securecloudRequest('/api/cases')).json();
  if(BEARER_MODE){
   for(let i=0;i<100&&!el('recovery-status').textContent.includes('admin role');i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('analyst_recovery_disabled',el('recovery-run').disabled);
   check('analyst_recovery_denied',(await w.securecloudRequest('/api/recovery/rehearse',{method:'POST'})).status===403);
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<100&&(el('recovery-run').disabled||!el('access-session-feedback').textContent.includes('admin'));i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('admin_session_for_recovery',el('access-session-feedback').textContent.includes('admin')&&!el('recovery-run').disabled);
  }else{
   for(let i=0;i<100&&el('recovery-run').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  }
  el('recovery-run').click();
  for(let i=0;i<100&&el('recovery-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  const report=(await (await w.securecloudRequest('/api/recovery/status')).json()).last_rehearsal;
  check('recovery_completed',report?.passed===true&&Object.values(report.checks).every(Boolean));
  check('workflow_and_workspace_binding_tables',report?.table_count===9&&el('recovery-tables').children.length===9);
  check('disposable_restore',report?.active_workspace_modified===false&&report?.copies_retained===false);
  const after=await (await w.securecloudRequest('/api/cases')).json();check('active_cases_unchanged',JSON.stringify(before)===JSON.stringify(after));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('recovery-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const recoveryExport=exported?JSON.parse(await exported.text()):{};check('recovery_export',recoveryExport.passed===true&&recoveryExport.table_count===9);
  el('recovery-heading').scrollIntoView();
  const overflow=Array.from(d.querySelectorAll('.implementation-recovery,#recovery-run,#recovery-export,#recovery-summary,#recovery-checks')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('recovery_geometry',overflow.length===0&&d.documentElement.scrollWidth<=client+1);
 }
 if(REVIEW_PACKAGE){
  if(BEARER_MODE&&RECOVERY){
   el('access-token').value=TEST_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<100&&(!el('review-package-download').disabled||!el('access-session-feedback').textContent.includes('analyst'));i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('analyst_session_restored_after_recovery',el('access-session-feedback').textContent.includes('analyst')&&el('review-package-download').disabled);
  }
  let status=(await (await w.securecloudRequest('/api/review-package/status')).json());
  check('review_package_status',status.available===true&&status.selected_files>0&&/^[0-9a-f]{64}$/.test(status.content_id));
  check('review_package_unassessed',status.independent_review==='not_assessed');
  if(BEARER_MODE){
   for(let i=0;i<100&&!el('review-package-status').textContent.includes('reviewer or admin');i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('analyst_package_disabled',el('review-package-download').disabled);
   check('analyst_package_denied',(await w.securecloudRequest('/api/review-package',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({expected_content_id:status.content_id})})).status===403);
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<100&&(el('review-package-download').disabled||!el('access-session-feedback').textContent.includes('admin'));i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('admin_package_enabled',!el('review-package-download').disabled&&el('access-session-feedback').textContent.includes('admin'));
  }else{
   for(let i=0;i<100&&el('review-package-download').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  }
  status=(await (await w.securecloudRequest('/api/review-package/status')).json());
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('review-package-download').click();
  for(let i=0;i<100&&!el('review-package-feedback').textContent.includes('package prepared');i++)await new Promise(resolve=>setTimeout(resolve,50));
  w.HTMLAnchorElement.prototype.click=originalClick;
  const bytes=exported?new Uint8Array(await exported.arrayBuffer()):new Uint8Array();
  check('review_package_zip',bytes.length>0&&bytes[0]===80&&bytes[1]===75&&bytes[2]===3&&bytes[3]===4&&exported.type==='application/zip');
  check('review_package_bound_source',el('review-package-feedback').textContent.includes(status.content_id.slice(0,12)));
  check('review_package_not_approval',el('review-package-feedback').textContent.includes('remains unassessed'));
  el('review-package').scrollIntoView();
  const overflow=Array.from(d.querySelectorAll('#review-package,#review-package-id,#review-package-download')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('review_package_geometry',overflow.length===0&&d.documentElement.scrollWidth<=client+1);
  details.review_package={selected_files:status.selected_files,source_bytes:status.source_bytes,zip_bytes:bytes.length,content_id:status.content_id};
 }
 if(ENTERPRISE_DELIVERY){
  for(let i=0;i<150&&el('delivery-handoff-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  const initial=(await (await w.securecloudRequest('/api/development-status')).json());
  check('delivery_ten_work_packages',el('delivery-phase').options.length===10&&initial.phases.length===10);
  check('delivery_selected_source',el('delivery-source').textContent===initial.source_id&&/^[a-f0-9]{64}$/.test(initial.source_id));
  check('delivery_no_release_authority',initial.enterprise_release_approved===false&&initial.production_ready===false&&initial.phases.every(p=>p.enterprise_release_authority===false));
  check('delivery_initial_bounds',el('delivery-phase').value==='R01'&&el('delivery-previous').disabled&&!el('delivery-next').disabled);
  let allPhases=true;
  for(const phase of initial.phases){
   el('delivery-phase').value=phase.id;el('delivery-phase').dispatchEvent(new w.Event('change'));
   allPhases=allPhases&&el('delivery-detail').textContent.includes(phase.title)&&el('delivery-detail').textContent.includes(phase.acceptance_needed)&&el('delivery-detail').querySelectorAll('a').length===phase.evidence.length;
  }
  check('delivery_all_phase_details',allPhases&&el('delivery-next').disabled&&!el('delivery-previous').disabled);
  el('delivery-previous').click();check('delivery_previous',el('delivery-phase').value==='R09');
  el('delivery-next').click();check('delivery_next',el('delivery-phase').value==='R10');
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('delivery-handoff-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const handoff=exported?JSON.parse(await exported.text()):{};
  check('delivery_full_handoff',handoff.phases?.length===10&&handoff.source_id===initial.source_id&&handoff.enterprise_release_approved===false);
  if(BEARER_MODE){
   check('delivery_analyst_cannot_run',el('delivery-run-pilot').disabled&&(await w.securecloudRequest('/api/pilot/rehearse',{method:'POST'})).status===403);
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(el('delivery-run-pilot').disabled||!el('access-session-feedback').textContent.includes('admin'));i++)await new Promise(resolve=>setTimeout(resolve,50));
   check('delivery_admin_can_run',!el('delivery-run-pilot').disabled);
  }else{check('delivery_fixture_can_run',!el('delivery-run-pilot').disabled);}
  const before=await (await w.securecloudRequest('/api/cases')).text();
  el('delivery-run-pilot').click();
  check('delivery_running_feedback',el('delivery-run-pilot').disabled&&el('delivery-feedback').textContent.includes('Running'));
  for(let i=0;i<300&&(!el('delivery-feedback').textContent.includes('pilot passed')||el('delivery-run-pilot').disabled);i++)await new Promise(resolve=>setTimeout(resolve,50));
  const completed=(await (await w.securecloudRequest('/api/development-status')).json()),pilot=completed.pilot.last_rehearsal;
  check('delivery_pilot_passed',pilot?.passed_local_rehearsal===true&&Object.keys(pilot.checks).length>=15&&Object.values(pilot.checks).every(v=>v===true));
  check('delivery_pilot_no_human_claim',pilot?.human_participants===0&&pilot.human_identity_established===false&&pilot.enterprise_release_approved===false);
  check('delivery_active_workspace_preserved',pilot?.active_workspace_modified===false&&(await (await w.securecloudRequest('/api/cases')).text())===before);
  check('delivery_pilot_details',el('delivery-phase').value==='R10'&&el('delivery-pilot-details').open&&el('delivery-pilot-checks').querySelectorAll('li').length===Object.keys(pilot?.checks||{}).length);
  const request=w.securecloudRequest;
  w.securecloudRequest=(path,options)=>path==='/api/development-status'?Promise.reject(new Error('Generated unavailable response')):request(path,options);
  el('delivery-refresh').click();
  for(let i=0;i<100&&!el('delivery-status').textContent.includes('unavailable');i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('delivery_error_clears_controls',el('delivery-handoff-export').disabled&&el('delivery-run-pilot').disabled&&el('delivery-source').textContent==='Unavailable');
  w.securecloudRequest=request;el('delivery-refresh').click();
  for(let i=0;i<150&&el('delivery-handoff-export').disabled;i++)await new Promise(resolve=>setTimeout(resolve,50));
  check('delivery_refresh_recovers',!el('delivery-handoff-export').disabled&&el('delivery-phase').options.length===10);
  el('enterprise-acceptance').scrollIntoView();
  const outside=Array.from(d.querySelectorAll('#enterprise-acceptance,.delivery-metrics article,.delivery-detail,#delivery-phase,#delivery-handoff-export,#delivery-run-pilot')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('delivery_responsive_geometry',outside.length===0&&d.documentElement.scrollWidth<=client+1);
  check('delivery_accessible_controls',!!d.querySelector('label[for="delivery-phase"]')&&el('delivery-feedback').getAttribute('role')==='status'&&el('delivery-run-pilot').getAttribute('aria-describedby')==='delivery-pilot-role');
  details.delivery={source_id:initial.source_id,phases:initial.phases.length,pilot_checks:Object.keys(pilot?.checks||{}).length,local_gates_verified:completed.summary.local_gates_verified};
 }
 if(OFFLINE_AI){
  const pause=()=>new Promise(resolve=>setTimeout(resolve,30));
  for(let i=0;i<150&&el('offline-ai-demo').disabled;i++)await pause();
  check('offline_benchmark_loaded',/^[a-f0-9]{64}$/.test(el('offline-ai-source').textContent)&&!el('offline-ai-demo').disabled);
  const sample=await (await w.securecloudRequest('/api/offline-ai/example')).json();
  const benchmark=await (await w.securecloudRequest('/api/offline-ai/benchmark')).json();
  check('offline_benchmark_generated',benchmark.classification==='generated_contract_benchmark'&&benchmark.scenarios.length===6&&sample.input_origin==='generated_example');
  el('offline-ai-demo').click();
  for(let i=0;i<150&&el('offline-ai-export').disabled;i++)await pause();
  check('offline_example_cards',el('offline-ai-summary').children.length===2&&el('offline-ai-summary').firstChild.textContent.includes('6 / 6')&&el('offline-ai-summary').lastChild.textContent.includes('4 / 6'));
  check('offline_missing_cost_visible',el('offline-ai-summary').lastChild.textContent.includes('Not supplied')&&el('offline-ai-form').getAttribute('aria-busy')==='false');
  el('offline-ai-filter').value='B';el('offline-ai-filter').dispatchEvent(new w.Event('change'));
  check('offline_case_details',el('offline-ai-rows').children.length===6&&el('offline-ai-rows').textContent.includes('reported execution error'));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('offline-ai-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const report=exported?JSON.parse(await exported.text()):{};
  check('offline_private_export',report.classification==='private_imported_ai_contract_evaluation'&&report.model_execution_verified===false&&report.telemetry_verified===false&&report.input_retained===false&&report.enterprise_release_approved===false);
  check('offline_paired_declared_latency',report.paired_latency?.[0].paired_completed_scenarios===4&&report.paired_latency[0].median_first_minus_second_ms===-10);
  async function upload(text){
   const transfer=new w.DataTransfer();transfer.items.add(new w.File([text],'generated-offline-test.json',{type:'application/json'}));el('offline-ai-file').files=transfer.files;
   el('offline-ai-form').requestSubmit();
   for(let i=0;i<150&&(el('offline-ai-form').getAttribute('aria-busy')==='true'||el('offline-ai-file').value!=='');i++)await pause();
  }
  sample.candidates[0].records[0].response.PRIVATE_FIELD='PRIVATE-OFFLINE-REPLY-<img>';
  await upload(JSON.stringify(sample));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('offline-ai-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const privateReport=exported?JSON.parse(await exported.text()):{};
  check('offline_raw_reply_omitted',privateReport.candidates?.[0].policy_matches===5&&!JSON.stringify(privateReport).includes('PRIVATE')&&!el('offline-ai-evaluation').textContent.includes('PRIVATE-OFFLINE'));
  check('offline_file_cleared',el('offline-ai-file').value==='');
  await upload('{"PRIVATE-MALFORMED"');
  check('offline_invalid_input_clears_results',el('offline-ai-export').disabled&&el('offline-ai-summary').children.length===0&&el('offline-ai-feedback').textContent.includes('Invalid offline evaluation'));
  await upload(JSON.stringify({...sample,benchmark_id:'0'.repeat(64)}));
  check('offline_stale_benchmark_rejected',el('offline-ai-export').disabled&&el('offline-ai-feedback').textContent.includes('Benchmark changed'));
  const request=w.securecloudRequest;let release=null;
  w.securecloudRequest=(path,options)=>path==='/api/offline-ai/evaluate'?new Promise(resolve=>{release=async()=>{const response=await request(path,options);resolve(response);};}):request(path,options);
  el('offline-ai-demo').click();
  for(let i=0;i<100&&!release;i++)await pause();
  check('offline_pending_state',!!release&&el('offline-ai-form').getAttribute('aria-busy')==='true'&&el('offline-ai-demo').disabled);
  el('offline-ai-clear').click();if(release)await release();
  for(let i=0;i<5;i++)await pause();
  check('offline_clear_ignores_late_response',el('offline-ai-export').disabled&&el('offline-ai-summary').children.length===0&&el('offline-ai-feedback').textContent.includes('cleared')&&el('offline-ai-form').getAttribute('aria-busy')==='false');
  w.securecloudRequest=request;
  w.securecloudRequest=(path,options)=>path==='/api/offline-ai/benchmark'?Promise.reject(new Error('Generated unavailable response')):request(path,options);
  el('offline-ai-refresh').click();
  for(let i=0;i<100&&!el('offline-ai-status').textContent.includes('unavailable');i++)await pause();
  check('offline_unavailable_clears_downloads',el('offline-ai-benchmark').disabled&&el('offline-ai-demo').disabled&&el('offline-ai-source').textContent==='Unavailable');
  w.securecloudRequest=request;el('offline-ai-refresh').click();
  for(let i=0;i<150&&el('offline-ai-demo').disabled;i++)await pause();
  check('offline_refresh_recovers',!el('offline-ai-demo').disabled&&el('offline-ai-source').textContent===benchmark.benchmark_id);
  if(BEARER_MODE){
   el('access-token').value=VIEWER_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(!el('offline-ai-demo').disabled||!el('access-session-feedback').textContent.includes('viewer'));i++)await pause();
   check('offline_viewer_controls_disabled',el('offline-ai-demo').disabled&&el('offline-ai-file').disabled&&!el('offline-ai-benchmark').disabled);
   check('offline_viewer_server_denied',(await w.securecloudRequest('/api/offline-ai/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sample)})).status===403);
  }
  check('offline_labeled_status_controls',!!d.querySelector('label[for="offline-ai-file"]')&&!!d.querySelector('label[for="offline-ai-filter"]')&&el('offline-ai-feedback').getAttribute('role')==='status');
  el('offline-ai-evaluation').scrollIntoView();
  const outside=Array.from(d.querySelectorAll('#offline-ai-evaluation,#offline-ai-file,#offline-ai-summary article')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('offline_responsive_geometry',outside.length===0&&d.documentElement.scrollWidth<=client+1);
  details.offline_ai={benchmark_id:benchmark.benchmark_id,generated_cases:benchmark.scenarios.length,raw_replies_exported:false};
 }
 if(OPERATIONS_PROBE){
  const pause=()=>new Promise(resolve=>setTimeout(resolve,30));
  if(BEARER_MODE){
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(!el('access-session-feedback').textContent.includes('admin')||el('operations-rows').children.length===0);i++)await pause();
  }
  for(let i=0;i<150&&el('operations-export').disabled;i++)await pause();
  check('operations_checks_loaded',el('operations-checks').children.length===3&&el('operations').getAttribute('aria-busy')==='false');
  check('operations_reference_checks_pass',Array.from(el('operations-checks').children).every(n=>n.dataset.passed==='true'));
  await w.securecloudRequest('/api/PRIVATE-OPERATIONS-PATH?PRIVATE-OPERATIONS-QUERY=1');
  el('operations-refresh').click();
  for(let i=0;i<150&&el('operations-export').disabled;i++)await pause();
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('operations-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const operations=exported?JSON.parse(await exported.text()):{};
  check('operations_export_scope',operations.classification==='private_local_operations_snapshot'&&operations.production_ready===false&&operations.readiness.production_ready===false&&operations.readiness.ready_for_local_reference===true);
  check('operations_bounded_series',operations.metrics?.series.length<=65&&operations.metrics?.summary.requests>0&&operations.metrics.series.every(n=>n.route_template.startsWith('/api/')||['unresolved','other_routes'].includes(n.route_template)));
  check('operations_count_reconciliation',operations.metrics?.series.reduce((n,r)=>n+r.requests,0)===operations.metrics?.summary.requests&&operations.metrics?.summary.duration_histogram.reduce((n,r)=>n+r.count,0)===operations.metrics?.summary.requests);
  check('operations_omits_private_path_query',!JSON.stringify(operations).includes('PRIVATE-OPERATIONS'));
  check('operations_header_timing_labeled',operations.metrics?.scope.includes('response headers')&&operations.metrics.scope.includes('not body completion')&&operations.metrics.persistent===false);
  check('operations_metrics_rendered',el('operations-summary').children.length===4&&el('operations-rows').children.length>0&&el('operations-buckets').children.length===9);
  const request=w.securecloudRequest;
  w.securecloudRequest=async(path,options)=>{
   const response=await request(path,options);
   if(path!=='/api/operations/readiness')return response;
   const report=await response.json();report.ready_for_local_reference=false;report.checks.reference_environment=false;
   return new w.Response(JSON.stringify(report),{status:503,headers:{'Content-Type':'application/json'}});
  };
  el('operations-refresh').click();
  for(let i=0;i<150&&(el('operations-export').disabled||!el('operations-status').textContent.includes('need attention'));i++)await pause();
  check('operations_503_diagnostics_visible',!el('operations-export').disabled&&el('operations-status').textContent.includes('need attention')&&el('operations-checks').querySelector('[data-passed="false"]'));
  w.securecloudRequest=(path,options)=>path==='/api/operations/metrics'?Promise.reject(new Error('Generated unavailable response')):request(path,options);
  el('operations-refresh').click();
  for(let i=0;i<150&&(el('operations-export').disabled||!el('operations-metrics-status').textContent.includes('unavailable'));i++)await pause();
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('operations-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const partial=exported?JSON.parse(await exported.text()):{};
  check('operations_partial_export_has_no_stale_metrics',partial.metrics===null&&partial.readiness?.checks.database_query===true&&el('operations-summary').children.length===0);
  w.securecloudRequest=(path,options)=>path==='/api/operations/readiness'?Promise.reject(new Error('Generated unavailable response')):request(path,options);
  el('operations-refresh').click();
  for(let i=0;i<100&&!el('operations-status').textContent.includes('unavailable');i++)await pause();
  check('operations_failure_clears_export',el('operations-export').disabled&&el('operations-checks').children.length===0&&el('operations').getAttribute('aria-busy')==='false');
  w.securecloudRequest=request;el('operations-refresh').click();
  for(let i=0;i<150&&el('operations-export').disabled;i++)await pause();
  check('operations_refresh_recovers',!el('operations-export').disabled&&el('operations-rows').children.length>0);
  if(BEARER_MODE){
   let release=null;
   w.securecloudRequest=(path,options)=>{
    if(path!=='/api/operations/metrics')return request(path,options);
    const pending=request(path,options);
    return new Promise(resolve=>{release=async()=>resolve(await pending);});
   };
   el('operations-refresh').click();
   for(let i=0;i<150&&!release;i++)await pause();
   el('access-token').value=VIEWER_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(!el('access-session-feedback').textContent.includes('viewer')||el('operations-export').disabled);i++)await pause();
   if(release)await release();for(let i=0;i<5;i++)await pause();
   exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('operations-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
   const viewer=exported?JSON.parse(await exported.text()):{};
   check('operations_late_admin_response_not_exposed',!!release&&viewer.metrics===null&&viewer.readiness?.can_read_metrics===false&&el('operations-summary').children.length===0&&el('operations-rows').children.length===0);
   w.securecloudRequest=request;
   check('operations_viewer_server_denied',(await w.securecloudRequest('/api/operations/metrics')).status===403);
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(!el('access-session-feedback').textContent.includes('admin')||el('operations-rows').children.length===0);i++)await pause();
  }
  el('operations').scrollIntoView();
  const outside=Array.from(d.querySelectorAll('#operations,#operations-checks p,#operations-summary article,#operations-export')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('operations_responsive_geometry',outside.length===0&&d.documentElement.scrollWidth<=client+1);
  check('operations_status_controls',el('operations-status').getAttribute('role')==='status'&&el('operations-feedback').getAttribute('role')==='status'&&el('operations-refresh').getBoundingClientRect().height>=44);
  details.operations={bounded_series:operations.metrics?.series.length,observed_requests:operations.metrics?.summary.requests,raw_paths_included:false,production_ready:false};
 }
 if(CLOUD_SNAPSHOT_PROBE){
  const pause=()=>new Promise(resolve=>setTimeout(resolve,30));
  if(BEARER_MODE&&!el('access-session-feedback').textContent.includes('admin')){
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&!el('access-session-feedback').textContent.includes('admin');i++)await pause();
  }
  for(let i=0;i<150&&el('snapshot-demo').disabled;i++)await pause();
  const sample=await (await w.securecloudRequest('/api/cloud-snapshots/example')).json(),spec=await (await w.securecloudRequest('/api/cloud-snapshots/catalog')).json();
  check('snapshot_catalog_loaded',!el('snapshot-demo').disabled&&spec.expected_resources.length===6&&el('snapshot-source').textContent===spec.catalog_id);
  el('snapshot-demo').click();for(let i=0;i<150&&el('snapshot-export').disabled;i++)await pause();
  check('snapshot_comparison_rendered',el('snapshot-summary').children.length===4&&el('snapshot-providers').children.length===3&&el('snapshot-resources').children.length===6);
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('snapshot-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const report=exported?JSON.parse(await exported.text()):{};
  check('snapshot_complete_partial_stale_distinguished',report.summary?.missing_from_complete===1&&report.summary.not_observed_in_partial===1&&report.summary.not_assessed===2);
  check('snapshot_no_authority_claim',report.classification==='private_offline_cloud_comparison'&&report.resource_deletion_established===false&&report.source_authorization_verified===false&&report.live_connections===0&&report.enterprise_release_approved===false&&report.uploaded_records_retained===false);
  check('snapshot_counts_reconcile',['unchanged','changed','missing_from_complete','not_observed_in_partial','not_assessed'].reduce((n,k)=>n+report.summary[k],0)===6);
  el('snapshot-provider').value='AWS';el('snapshot-provider').dispatchEvent(new w.Event('change'));
  check('snapshot_provider_filter',el('snapshot-resources').children.length===2&&el('snapshot-resources').textContent.includes('not observed in partial'));
  async function upload(text){
   const transfer=new w.DataTransfer();transfer.items.add(new w.File([text],'generated-snapshot.json',{type:'application/json'}));el('snapshot-file').files=transfer.files;el('snapshot-form').requestSubmit();
   for(let i=0;i<150&&(el('snapshot-form').getAttribute('aria-busy')==='true'||el('snapshot-file').value!=='');i++)await pause();
  }
  sample.batches[0].records[0].demo_owner='PRIVATE-SNAPSHOT-OWNER';sample.batches[0].records[1].demo_group='PRIVATE-SNAPSHOT-ID';
  await upload(JSON.stringify(sample));
  exported=null;w.HTMLAnchorElement.prototype.click=function(){};el('snapshot-export').click();w.HTMLAnchorElement.prototype.click=originalClick;
  const privateReport=exported?JSON.parse(await exported.text()):{};
  check('snapshot_unknown_values_omitted',privateReport.summary?.changed===1&&!JSON.stringify(privateReport).includes('PRIVATE-SNAPSHOT')&&privateReport.resources.every(r=>spec.expected_resources.some(p=>p.id===r.id)));
  check('snapshot_file_input_cleared',el('snapshot-file').value==='');
  await upload('{"PRIVATE-SNAPSHOT-MALFORMED"');
  check('snapshot_invalid_clears_export',el('snapshot-export').disabled&&el('snapshot-summary').children.length===0&&el('snapshot-feedback').textContent.includes('Invalid cloud snapshot'));
  await upload(JSON.stringify({...sample,catalog_id:'0'.repeat(64)}));
  check('snapshot_stale_catalog_denied',el('snapshot-export').disabled&&el('snapshot-feedback').textContent.includes('Cloud catalog changed'));
  const request=w.securecloudRequest;let release=null;
  w.securecloudRequest=(path,options)=>path==='/api/cloud-snapshots/compare'?new Promise(resolve=>{release=async()=>resolve(await request(path,options));}):request(path,options);
  el('snapshot-demo').click();for(let i=0;i<150&&!release;i++)await pause();
  el('snapshot-clear').click();if(release)await release();for(let i=0;i<5;i++)await pause();
  check('snapshot_clear_ignores_pending_result',!!release&&el('snapshot-export').disabled&&el('snapshot-summary').children.length===0&&el('snapshot-feedback').textContent.includes('cleared'));
  w.securecloudRequest=(path,options)=>path==='/api/cloud-snapshots/catalog'?Promise.reject(new Error('Generated unavailable response')):request(path,options);
  el('snapshot-refresh').click();for(let i=0;i<150&&!el('snapshot-status').textContent.includes('unavailable');i++)await pause();
  check('snapshot_unavailable_disables_controls',el('snapshot-catalog').disabled&&el('snapshot-demo').disabled&&el('snapshot-source').textContent==='Unavailable');
  w.securecloudRequest=request;el('snapshot-refresh').click();for(let i=0;i<150&&el('snapshot-demo').disabled;i++)await pause();
  check('snapshot_refresh_recovers',!el('snapshot-demo').disabled&&el('snapshot-source').textContent===spec.catalog_id);
  if(BEARER_MODE){
   release=null;w.securecloudRequest=(path,options)=>{
    if(path!=='/api/cloud-snapshots/compare')return request(path,options);
    const pending=request(path,options);return new Promise(resolve=>{release=async()=>resolve(await pending);});
   };
   el('snapshot-demo').click();for(let i=0;i<150&&!release;i++)await pause();
   el('access-token').value=VIEWER_TOKEN_VALUE;el('access-session-form').requestSubmit();
   for(let i=0;i<150&&(!el('access-session-feedback').textContent.includes('viewer')||!el('snapshot-demo').disabled||el('snapshot-catalog').disabled);i++)await pause();
   if(release)await release();for(let i=0;i<5;i++)await pause();
   check('snapshot_late_authorized_result_not_exposed',!!release&&el('snapshot-export').disabled&&el('snapshot-summary').children.length===0&&el('snapshot-file').disabled);
   w.securecloudRequest=request;
   check('snapshot_viewer_server_denied',(await w.securecloudRequest('/api/cloud-snapshots/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sample)})).status===403);
   el('access-token').value=ADMIN_TOKEN_VALUE;el('access-session-form').requestSubmit();for(let i=0;i<150&&el('snapshot-demo').disabled;i++)await pause();
  }
  const oldSearch=el('navigation-search').value;el('navigation-search').value='snapshot';el('navigation-search').dispatchEvent(new w.Event('input'));
  const visible=Array.from(nav.querySelectorAll('.nav-group a')).filter(a=>!a.hidden);
  check('snapshot_navigation_discovery',visible.length===1&&visible[0].hash==='#connectors');
  el('navigation-search').value=oldSearch;el('navigation-search').dispatchEvent(new w.Event('input'));
  el('snapshot-provider').value='';el('snapshot-demo').click();for(let i=0;i<150&&el('snapshot-export').disabled;i++)await pause();
  check('snapshot_labeled_status_controls',!!d.querySelector('label[for="snapshot-file"]')&&!!d.querySelector('label[for="snapshot-provider"]')&&el('snapshot-feedback').getAttribute('role')==='status');
  el('offline-cloud').scrollIntoView();
  const outside=Array.from(d.querySelectorAll('#offline-cloud,#snapshot-file,#snapshot-summary article,#snapshot-export')).filter(n=>{const r=n.getBoundingClientRect();return r.width&&(r.left< -1||r.right>client+1);});
  check('snapshot_responsive_geometry',outside.length===0&&d.documentElement.scrollWidth<=client+1);
  details.cloud_snapshot={catalog_id:spec.catalog_id,generated_resources:6,unknown_uploaded_values_exported:false,live_connections:0};
 }
 await fetch('/result',{method:'POST',body:JSON.stringify({width:WIDTH,checks,details,passed:Object.values(checks).every(Boolean)})});
});
'''

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith('/probe/'):
            width=int(self.path.rsplit('/',1)[1])
            script=PROBE.replace('WIDTH',str(width)).replace('APPLICATION','true' if CLIENT else 'false').replace('IMPLEMENTATION','true' if '--implementation' in sys.argv else 'false').replace('RECOVERY','true' if '--recovery' in sys.argv else 'false').replace('REVIEW_PACKAGE','true' if '--review-package' in sys.argv else 'false').replace('BEARER_MODE','true' if LAB_TOKEN else 'false').replace('WORKSPACE_MODE','true' if '--workspace-bound' in sys.argv else 'false').replace('WORKFLOW_AUDIT','true' if '--workflow-audit' in sys.argv else 'false').replace('CASE_RETRY','true' if '--case-retry' in sys.argv else 'false').replace('ENTERPRISE_DELIVERY','true' if '--enterprise-delivery' in sys.argv else 'false').replace('TEST_TOKEN_VALUE',json.dumps(LAB_TOKEN)).replace('ADMIN_TOKEN_VALUE',json.dumps(LAB_ADMIN_TOKEN)).replace('VIEWER_TOKEN_VALUE',json.dumps(LAB_VIEWER_TOKEN)).replace('OFFLINE_AI','true' if '--offline-ai' in sys.argv else 'false').replace('OPERATIONS_PROBE','true' if '--operations' in sys.argv else 'false').replace('CLOUD_SNAPSHOT_PROBE','true' if '--cloud-snapshots' in sys.argv else 'false')
            body=(f'<!doctype html><meta charset="utf-8"><style>body{{margin:0;display:flex;justify-content:center}}iframe{{border:0;flex:none}}</style><iframe title="Dashboard UI check" width="{width}" height="900" src="/"></iframe><script>{script}</script>').encode()
            self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(body)
        elif self.path.startswith('/api/') and CLIENT:
            response=CLIENT.get(self.path,headers={'Authorization':self.headers.get('Authorization','')})
            self.send_response(response.status_code);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(response.content)
        else:
            super().do_GET()

    def do_POST(self):
        if self.path.startswith('/api/') and CLIENT:
            forwarded={'Content-Type':'application/json','Authorization':self.headers.get('Authorization','')}
            if self.headers.get('Idempotency-Key') is not None:
                forwarded['Idempotency-Key']=self.headers['Idempotency-Key']
            response=CLIENT.post(self.path,content=self.rfile.read(int(self.headers['Content-Length'])),headers=forwarded)
            self.send_response(response.status_code)
            for name in ['Content-Type','Content-Disposition','X-Review-Content-ID','Cache-Control']:
                if name in response.headers:self.send_header(name,response.headers[name])
            self.end_headers();self.wfile.write(response.content)
            return
        data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        RESULTS[data['width']]=data
        self.send_response(200);self.end_headers();self.wfile.write(b'{}')

def run():
    global CLIENT, LAB_TOKEN, LAB_ADMIN_TOKEN, LAB_VIEWER_TOKEN
    if '--workspace-bound' in sys.argv and '--bearer' not in sys.argv:
        raise ValueError('Workspace-bound browser replay requires bearer mode')
    application='--application' in sys.argv or '--bearer' in sys.argv or '--accessibility' in sys.argv
    if '--accessibility' in sys.argv and '--bearer' in sys.argv:
        raise ValueError('The accessibility fixture runner does not cover bearer mode')
    output=ROOT/'evidence'/('recovery-ui-bearer' if '--bearer' in sys.argv else 'recovery-ui') if '--recovery' in sys.argv else ROOT/'evidence'/('implementation-ui-bearer' if '--bearer' in sys.argv else 'implementation-ui' if '--implementation' in sys.argv else 'roadmap-ui-integrated' if application else 'roadmap-ui')
    if '--accessibility' in sys.argv:
        output=ROOT/'evidence'/'accessibility-ui'
        if '--review-package-audit' in sys.argv:output=ROOT/'evidence'/'review-package-accessibility'
    if '--review-package' in sys.argv:
        output=ROOT/'evidence'/('review-package-ui-bearer' if '--bearer' in sys.argv else 'review-package-ui')
    if '--environment' in sys.argv:
        output=ROOT/'evidence'/('environment-ui-bearer' if '--bearer' in sys.argv else 'environment-ui')
    if '--workspace-bound' in sys.argv:
        output=ROOT/'evidence'/'workspace-binding-ui'
    if '--workflow-audit' in sys.argv:
        output=ROOT/'evidence'/('workflow-audit-ui-bearer' if '--bearer' in sys.argv else 'workflow-audit-ui')
    if '--case-retry' in sys.argv:
        output=ROOT/'evidence'/('case-retry-ui-bearer' if '--bearer' in sys.argv else 'case-retry-ui')
    if '--enterprise-delivery' in sys.argv:
        output=ROOT/'evidence'/('enterprise-delivery-ui-bearer' if '--bearer' in sys.argv else 'enterprise-delivery-ui')
    if '--offline-ai' in sys.argv:
        output=ROOT/'evidence'/('offline-ai-ui-bearer' if '--bearer' in sys.argv else 'offline-ai-ui')
    if '--operations' in sys.argv:
        output=ROOT/'evidence'/('operations-ui-bearer' if '--bearer' in sys.argv else 'operations-ui')
    if '--cloud-snapshots' in sys.argv:
        output=ROOT/'evidence'/('cloud-snapshot-ui-bearer' if '--bearer' in sys.argv else 'cloud-snapshot-ui')
    output.mkdir(parents=True,exist_ok=True)
    browser=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'securecloud'/'static')))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with TemporaryDirectory(prefix='roadmap-browser-') as temp:
            if application:
                sys.path.insert(0,str(ROOT))
                from fastapi.testclient import TestClient
                from securecloud.app import create_app
                from securecloud.access import AccessSettings
                settings=AccessSettings()
                if '--bearer' in sys.argv:
                    from datetime import datetime,timedelta,timezone
                    import jwt
                    from cryptography.hazmat.primitives.asymmetric import rsa
                    from cryptography.hazmat.primitives import serialization
                    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
                    public=key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
                    settings=AccessSettings('bearer',public,'urn:securecloud:browser-lab','securecloud-browser-api','browser-workspace' if '--workspace-bound' in sys.argv else '')
                    workspace_claim={'workspace_id':settings.workspace_id} if settings.workspace_id else {}
                    now=datetime.now(timezone.utc)
                    LAB_TOKEN=jwt.encode({'sub':'generated-browser-analyst','roles':['analyst'],'iss':settings.issuer,'aud':settings.audience,'iat':now,'exp':now+timedelta(minutes=10),**workspace_claim},key,algorithm='RS256')
                    LAB_ADMIN_TOKEN=jwt.encode({'sub':'generated-browser-admin','roles':['admin'],'iss':settings.issuer,'aud':settings.audience,'iat':now,'exp':now+timedelta(minutes=10),**workspace_claim},key,algorithm='RS256')
                if LAB_TOKEN:
                    LAB_VIEWER_TOKEN=jwt.encode({"sub":"generated-browser-viewer","roles":["viewer"],"iss":settings.issuer,"aud":settings.audience,"iat":now,"exp":now+timedelta(minutes=10),**workspace_claim},key,algorithm="RS256")
                CLIENT=TestClient(create_app(Path(temp)/'probe.sqlite',access_settings=settings))
                if '--workflow-audit' in sys.argv:
                    seed_headers={'Authorization':'Bearer '+LAB_TOKEN} if LAB_TOKEN else {}
                    first_case=None
                    for _ in range(26):
                        created=CLIENT.post('/api/cases',headers=seed_headers,json={'event_id':'EVT-DEMO-02','note':'PRIVATE-AUDIT-NOTE generated fixture'})
                        if created.status_code!=201:raise RuntimeError('Audit fixture creation failed')
                        if first_case is None:first_case=created.json()['id']
                    if CLIENT.post(f'/api/cases/{first_case}/drafts',headers=seed_headers).status_code!=201:raise RuntimeError('Audit draft fixture failed')
                if '--accessibility' in sys.argv:
                    case=CLIENT.post('/api/cases',json={'event_id':'EVT-DEMO-02','note':'Generated accessibility fixture'}).json()['id']
                    CLIENT.post(f'/api/cases/{case}/drafts')
            for width in [1440,768,390,320]:
                process=subprocess.run([str(browser),'--headless=new','--disable-gpu','--in-process-gpu','--no-sandbox','--no-first-run','--disable-background-networking',f'--user-data-dir={temp}/{width}','--window-size=1600,1000','--force-device-scale-factor=1','--virtual-time-budget=30000' if '--enterprise-delivery' in sys.argv else '--virtual-time-budget=20000' if '--recovery' in sys.argv and '--review-package' in sys.argv else '--virtual-time-budget=10000',f'--screenshot={output / (str(width)+".png")}',f'http://127.0.0.1:{server.server_port}/probe/{width}'],capture_output=True,timeout=45)
                if process.returncode or width not in RESULTS:
                    raise RuntimeError(f'Browser probe missing for {width}, exit {process.returncode}: {process.stderr[-1000:]}')
                print(json.dumps(RESULTS[width]),flush=True)
    finally:
        server.shutdown();server.server_close()
        if CLIENT:
            CLIENT.close()
    report={'scope':('Real local application APIs via isolated TestClient database. '+('Ephemeral locally signed analyst token; no identity provider.' if LAB_TOKEN else 'Fixture mode.') if application else 'Standalone static UI; APIs intentionally unavailable.')+' Programmatic interactions in measured Chrome CSS frames; not manual accessibility or physical device acceptance.','results':list(RESULTS.values())}
    (output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    return all(r['passed'] for r in RESULTS.values())

if __name__=='__main__':
    if '--accessibility' in sys.argv:
        PROBE=(ROOT/'scripts'/'accessibility_probe.js').read_text(encoding='utf-8')
    raise SystemExit(0 if run() else 1)
