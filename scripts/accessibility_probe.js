/* Bounded rendered-DOM checks; not a WCAG conformance engine or assistive-technology test. */
const frame=document.querySelector('iframe');
frame.addEventListener('load',async()=>{
 const w=frame.contentWindow,d=frame.contentDocument,el=id=>d.getElementById(id),checks={};
 const pause=()=>new Promise(resolve=>setTimeout(resolve,50));
 for(let i=0;i<100&&el('health').dataset.state!=='available';i++)await pause();
 if(el('review-package-status'))for(let i=0;i<100&&el('review-package-status').textContent.startsWith('Checking');i++)await pause();
 const check=(key,value)=>checks[key]=!!value;
 if(el('workspace-navigation').hidden)el('navigation-toggle').click();
 d.querySelectorAll('.roadmap-card').forEach(node=>node.open=true);
 const visible=node=>!!node.getClientRects().length&&!node.closest('[hidden],[aria-hidden="true"]')&&w.getComputedStyle(node).visibility!=='hidden';
 const selector=node=>{const parts=[];for(let p=node;p&&p!==d.body;p=p.parentElement){if(p.id){parts.unshift('#'+p.id);break;}const siblings=Array.from(p.parentElement?.children||[]).filter(n=>n.tagName===p.tagName);parts.unshift(p.tagName.toLowerCase()+':nth-of-type('+(siblings.indexOf(p)+1)+')');}return parts.join(' > ');};
 const named=node=>{
  if(node.getAttribute('aria-label')?.trim())return true;
  const labelled=node.getAttribute('aria-labelledby');
  if(labelled&&labelled.split(/\s+/).every(id=>d.getElementById(id)?.textContent.trim()))return true;
  if(node.labels?.length&&Array.from(node.labels).some(label=>label.textContent.trim()))return true;
  return ['A','BUTTON','SUMMARY'].includes(node.tagName)&&!!node.textContent.trim();
 };
 const details={width:w.innerWidth,scope:'Rendered fixture mode with one pending case/draft and expanded roadmap details. No manual or screen-reader acceptance.'};
 check('application_data_loaded',el('health').dataset.state==='available');
 check('document_language',!!d.documentElement.lang.trim());
 check('main_and_h1',d.querySelectorAll('main').length===1&&d.querySelectorAll('h1').length===1);
 const ids=Array.from(d.querySelectorAll('[id]'),n=>n.id);check('unique_ids',new Set(ids).size===ids.length);
 const fields=Array.from(d.querySelectorAll('input:not([type="hidden"]),select,textarea')).filter(visible);
 const unnamedFields=fields.filter(n=>!named(n)).map(selector);details.unnamed_fields=unnamedFields;details.fields_checked=fields.length;check('form_control_names',fields.length>0&&unnamedFields.length===0);
 const actions=Array.from(d.querySelectorAll('button,a[href],summary')).filter(visible),unnamedActions=actions.filter(n=>!named(n)).map(selector);
 details.unnamed_actions=unnamedActions;details.actions_checked=actions.length;check('action_names',actions.length>0&&unnamedActions.length===0);
 const invalidRefs=[];
 d.querySelectorAll('[aria-controls],[aria-labelledby],[aria-describedby]').forEach(n=>['aria-controls','aria-labelledby','aria-describedby'].forEach(attribute=>{const value=n.getAttribute(attribute);if(value&&value.split(/\s+/).some(id=>!d.getElementById(id)))invalidRefs.push({selector:selector(n),attribute});}));
 details.invalid_aria_refs=invalidRefs;check('aria_references',invalidRefs.length===0);
 const tables=Array.from(d.querySelectorAll('table'));check('table_headers',tables.length>0&&tables.every(t=>t.querySelector('th')&&Array.from(t.querySelectorAll('th')).every(th=>['col','row','colgroup','rowgroup'].includes(th.scope))));details.tables_checked=tables.length;
 const images=Array.from(d.querySelectorAll('img'));details.images_checked=images.length;check('image_alternatives',images.every(n=>n.hasAttribute('alt')));
 check('no_positive_tabindex',Array.from(d.querySelectorAll('[tabindex]')).every(n=>n.tabIndex<=0));
 const rgb=value=>{const m=value.match(/^rgba?\(([^)]+)\)$/);if(!m)return null;const p=m[1].split(',').map(Number);return p.length>=3&&p.every(Number.isFinite)?[p[0],p[1],p[2],p[3]??1]:null;};
 const background=node=>{for(let p=node;p;p=p.parentElement)if(Number(w.getComputedStyle(p).opacity)!==1||w.getComputedStyle(p).filter!=='none')return null;for(let p=node;p;p=p.parentElement){const style=w.getComputedStyle(p);if(style.backgroundImage!=='none')return null;const color=rgb(style.backgroundColor);if(!color)return null;if(color[3]===1)return color;if(color[3]!==0)return null;}return [255,255,255,1];};
 const lum=color=>color.slice(0,3).map(c=>{c/=255;return c<=0.04045?c/12.92:((c+.055)/1.055)**2.4;}).reduce((sum,c,i)=>sum+c*[.2126,.7152,.0722][i],0);
 const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
 const combinations=new Map();let unsupported=0,textNodes=0;
 Array.from(d.querySelectorAll('body *')).filter(visible).forEach(node=>{
  if(!Array.from(node.childNodes).some(n=>n.nodeType===3&&n.textContent.trim())||node.closest('button:disabled,input:disabled,select:disabled,textarea:disabled'))return;
  textNodes++;const style=w.getComputedStyle(node),fg=rgb(style.color),bg=background(node);
  if(!fg||fg[3]!==1||!bg){unsupported++;return;}
  const size=parseFloat(style.fontSize),weight=parseInt(style.fontWeight)||400,threshold=size>=24||(size>=18.666&&weight>=700)?3:4.5;
  const contrast=ratio(fg,bg),key=JSON.stringify([fg,bg,threshold]);
  const item=combinations.get(key)||{foreground:fg.slice(0,3),background:bg.slice(0,3),required:threshold,ratio:Number(contrast.toFixed(3)),passed:contrast>=threshold,occurrences:0,sample_selector:selector(node)};
  item.occurrences++;combinations.set(key,item);
 });
 const blackWhite=ratio([0,0,0],[255,255,255]),sameColor=ratio([120,120,120],[120,120,120]);
 details.contrast={text_elements:textNodes,unsupported_background_or_alpha:unsupported,reference_values:{black_white:blackWhite,same_color:sameColor},combinations:Array.from(combinations.values())};
 check('supported_text_contrast',Math.abs(blackWhite-21)<1e-9&&sameColor===1&&combinations.size>0&&Array.from(combinations.values()).every(item=>item.passed));
 const focusable=Array.from(d.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex="0"]')).filter(n=>visible(n)&&!n.disabled);
 const focusFailures=[];let unsupportedFocus=0;
 for(const node of focusable){node.focus({preventScroll:true});const style=w.getComputedStyle(node),fg=rgb(style.outlineColor),bg=background(node.parentElement),width=parseFloat(style.outlineWidth);if(!bg)unsupportedFocus++;if(d.activeElement!==node||style.outlineStyle==='none'||width<2||!fg||(bg&&ratio(fg,bg)<3))focusFailures.push({selector:selector(node),outline:style.outlineColor,width,ratio:fg&&bg?Number(ratio(fg,bg).toFixed(3)):null});}
 details.focus={sampled:focusable.length,unsupported_background:unsupportedFocus,failures:focusFailures};check('sampled_focus_outlines',focusable.length>0&&focusFailures.length===0);
 check('no_horizontal_overflow',d.documentElement.scrollWidth<=d.documentElement.clientWidth+1);
 const report={width:WIDTH,checks,details,passed:Object.values(checks).every(Boolean)};
 await fetch('/result',{method:'POST',body:JSON.stringify(report)});
});

