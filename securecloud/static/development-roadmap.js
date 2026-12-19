/* Local roadmap snapshot; no operational authority or automatic readiness score. */
"use strict";
(() => {
const data = {
  "snapshot": "2026-12-19",
  "scope": "Documented local reference milestones and proposed enterprise work. Completion does not mean production acceptance.",
  "phases": [
    {
      "id": "P01",
      "title": "Foundation and scope",
      "status": "documented",
      "owner": "Project owner",
      "description": "12 foundation documents",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "None",
      "workspace": "#architecture",
      "evidence": "docs/README.md"
    },
    {
      "id": "P02",
      "title": "Detailed engineering design",
      "status": "documented",
      "owner": "Project owner",
      "description": "Design documents, static concept and fixtures",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P01",
      "workspace": "#architecture",
      "evidence": "docs/README.md"
    },
    {
      "id": "P03",
      "title": "Software foundation",
      "status": "documented",
      "owner": "Project owner",
      "description": "Local application foundation",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P02",
      "workspace": "#architecture",
      "evidence": "docs/23-Phase-3-Implementation.md"
    },
    {
      "id": "P04",
      "title": "Core workspace",
      "status": "documented",
      "owner": "Project owner",
      "description": "Inventory and fictional case workflow",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P03",
      "workspace": "#architecture",
      "evidence": "docs/24-Phase-4-Core-Application.md"
    },
    {
      "id": "P05",
      "title": "Assistant and review history",
      "status": "documented",
      "owner": "Project owner",
      "description": "Deterministic summaries and versioned reviews",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P04",
      "workspace": "#architecture",
      "evidence": "docs/25-Phase-5-Assistant-Governance.md"
    },
    {
      "id": "P06",
      "title": "Multi-cloud planning",
      "status": "documented",
      "owner": "Project owner",
      "description": "Generated provider records and planning arithmetic",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P05",
      "workspace": "#architecture",
      "evidence": "docs/26-Phase-6-Multi-Cloud-Planning.md"
    },
    {
      "id": "P07",
      "title": "Local quality and recovery",
      "status": "documented",
      "owner": "Project owner",
      "description": "Synthetic verification and disposable restore",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P06",
      "workspace": "#architecture",
      "evidence": "docs/27-Phase-7-Testing-Evaluation.md"
    },
    {
      "id": "P08",
      "title": "Portfolio evidence",
      "status": "documented",
      "owner": "Project owner",
      "description": "Engineering case study and runbook",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P07",
      "workspace": "#architecture",
      "evidence": "docs/28-Engineering-Case-Study.md"
    },
    {
      "id": "P09",
      "title": "Enterprise dashboard",
      "status": "documented",
      "owner": "Project owner",
      "description": "API-backed overview and workflow usability",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P08",
      "workspace": "#architecture",
      "evidence": "docs/32-Phase-9-Enterprise-Dashboard.md"
    },
    {
      "id": "P10",
      "title": "Identity policy rehearsal",
      "status": "documented",
      "owner": "Project owner",
      "description": "Generated policy scenarios; enforcement remains open",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P09",
      "workspace": "#architecture",
      "evidence": "docs/33-Phase-10-Identity-Access-Architecture.md"
    },
    {
      "id": "P11",
      "title": "Database architecture rehearsal",
      "status": "documented",
      "owner": "Project owner",
      "description": "Portable schema; PostgreSQL runtime remains open",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P10",
      "workspace": "#architecture",
      "evidence": "docs/34-Phase-11-Enterprise-Database-Architecture.md"
    },
    {
      "id": "P12",
      "title": "Governed AI contract",
      "status": "documented",
      "owner": "Project owner",
      "description": "Mock provider and abstention; real inference remains open",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P11",
      "workspace": "#architecture",
      "evidence": "docs/35-Phase-12-Governed-AI-Integration.md"
    },
    {
      "id": "P13",
      "title": "Connector contract",
      "status": "documented",
      "owner": "Project owner",
      "description": "Generated normalization; live accounts remain open",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P12",
      "workspace": "#architecture",
      "evidence": "docs/36-Phase-13-Multi-Cloud-Integration-Architecture.md"
    },
    {
      "id": "P14",
      "title": "Integrated local validation",
      "status": "documented",
      "owner": "Project owner",
      "description": "Local reference validation and gap assessment",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P13",
      "workspace": "#architecture",
      "evidence": "docs/37-Phase-14-Integrated-Release-Validation.md"
    },
    {
      "id": "P15",
      "title": "Recruiter demonstration",
      "status": "documented",
      "owner": "Project owner",
      "description": "Actual Windows capture and walkthrough",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P14",
      "workspace": "#architecture",
      "evidence": "docs/39-Recruiter-Demo-and-Visual-Evidence.md"
    },
    {
      "id": "P16",
      "title": "Sampled browser acceptance",
      "status": "documented",
      "owner": "Project owner",
      "description": "Recorded browser interactions and gallery",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P15",
      "workspace": "#architecture",
      "evidence": "evidence/browser-acceptance-verification.md"
    },
    {
      "id": "P17",
      "title": "Architecture portfolio",
      "status": "documented",
      "owner": "Project owner",
      "description": "Requirement traceability and design decisions",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P16",
      "workspace": "#architecture",
      "evidence": "docs/40-Phase-17-Enterprise-Architecture-Portfolio.md"
    },
    {
      "id": "P18",
      "title": "Governance dashboard",
      "status": "documented",
      "owner": "Project owner",
      "description": "27 requirements and proposed ownership",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P17",
      "workspace": "#architecture",
      "evidence": "docs/41-Phase-18-Architecture-Governance-Dashboard.md"
    },
    {
      "id": "P19",
      "title": "Quality and release governance",
      "status": "documented",
      "owner": "Project owner",
      "description": "Local quality gate; hosted CI remains open",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P18",
      "workspace": "#architecture",
      "evidence": "docs/42-Phase-19-Quality-Assurance-and-Release-Governance.md"
    },
    {
      "id": "P20",
      "title": "Local portfolio handover",
      "status": "documented",
      "owner": "Project owner",
      "description": "Reference handover and recorded CI blocker",
      "exit": "Historical milestone documented; consult linked evidence for verification scope.",
      "dependencies": "P19",
      "workspace": "#architecture",
      "evidence": "docs/43-Phase-20-Enterprise-Portfolio-Handover.md"
    },
    {
      "id": "R01",
      "title": "Latest revision verification",
      "status": "review",
      "owner": "Engineering owner",
      "description": "Windows regression and automated replay of all 30 navigation destinations are recorded. Pinned-runtime replay and final review remain pending.",
      "exit": "Recorded passing results, revision and browser findings.",
      "dependencies": "None",
      "workspace": "#overview",
      "evidence": "docs/76-Workspace-Navigation-Search.md"
    },
    {
      "id": "R02",
      "title": "Independent architecture review",
      "status": "review",
      "owner": "Independent reviewer — unassigned",
      "description": "Appoint a qualified reviewer and resolve accepted findings.",
      "exit": "Signed review record with findings and disposition.",
      "dependencies": "R01",
      "workspace": "#assessment",
      "evidence": "docs/73-Independent-Review-and-Real-World-Evidence-Preparation.md"
    },
    {
      "id": "R03",
      "title": "Identity and access implementation",
      "status": "planned",
      "owner": "Identity engineer — proposed",
      "description": "Local bearer verification, roles, separate-reviewer checks and optional single-workspace token/SQLite binding now exist. OIDC sign-in, managed tenant lifecycle, key rotation and external identity acceptance remain pending.",
      "exit": "Verified access boundaries and independent role acceptance.",
      "dependencies": "R02",
      "workspace": "#identity",
      "evidence": "docs/33-Phase-10-Identity-Access-Architecture.md"
    },
    {
      "id": "R04",
      "title": "PostgreSQL runtime",
      "status": "planned",
      "owner": "Backend engineer — proposed",
      "description": "SQLite persistence now uses a database boundary with actor attribution. A PostgreSQL adapter is implemented; driver installation, engine validation, migration and recovery acceptance remain pending.",
      "exit": "PostgreSQL integration and recovery results with data parity.",
      "dependencies": "R02",
      "workspace": "#data-governance",
      "evidence": "docs/34-Phase-11-Enterprise-Database-Architecture.md"
    },
    {
      "id": "R05",
      "title": "Real AI evaluation",
      "status": "planned",
      "owner": "AI engineer — proposed",
      "description": "Integrate an approved provider with grounded outputs and abstention.",
      "exit": "Representative quality, latency and cost results; documented failure cases.",
      "dependencies": "R03, R04; approved provider and data scope",
      "workspace": "#ai-governance",
      "evidence": "docs/35-Phase-12-Governed-AI-Integration.md"
    },
    {
      "id": "R06",
      "title": "Authorized read-only cloud source",
      "status": "planned",
      "owner": "Cloud owner — proposed",
      "description": "Connect one approved provider and reconcile source metadata.",
      "exit": "Verified read-only permissions, freshness and reconciliation evidence.",
      "dependencies": "R03, R04; cloud-owner authorization",
      "workspace": "#connectors",
      "evidence": "docs/36-Phase-13-Multi-Cloud-Integration-Architecture.md"
    },
    {
      "id": "R07",
      "title": "Participant evaluation",
      "status": "planned",
      "owner": "Evaluation facilitator — proposed",
      "description": "The dashboard now imports and analyzes task CSVs locally without saving rows. Run the prepared tasks with consenting participants; actual observations remain pending.",
      "exit": "Actual task observations and analysis with sample size and limitations.",
      "dependencies": "R01, R02; participant consent",
      "workspace": "#evaluation",
      "evidence": "docs/74-Facilitator-and-Evaluation-Session-Pack.md"
    },
    {
      "id": "R08",
      "title": "Accessibility and device acceptance",
      "status": "planned",
      "owner": "UX reviewer — proposed",
      "description": "Browser-driven keyboard replay is recorded across four CSS widths. Manual keyboard review, screen-reader, browser diversity and representative device acceptance remain pending.",
      "exit": "Recorded findings and resolved acceptance criteria.",
      "dependencies": "R03; repeat after material UI changes",
      "workspace": "#overview",
      "evidence": "docs/85-Browser-Driven-Keyboard-Verification.md"
    },
    {
      "id": "R09",
      "title": "Hosted CI and deployment validation",
      "status": "blocked",
      "owner": "Repository owner",
      "description": "Resolve the recorded billing/spending-limit condition and validate deployment.",
      "exit": "Successful hosted checks, reproducible build and rollback rehearsal.",
      "dependencies": "Account condition; R03, R04 before hosted app evaluation",
      "workspace": "#delivery-plan",
      "evidence": "evidence/phase20-hosted-ci-diagnosis.md"
    },
    {
      "id": "R10",
      "title": "Enterprise pilot and release decision",
      "status": "planned",
      "owner": "Sponsor and service owner — unassigned",
      "description": "Agree a bounded pilot, service ownership, monitoring and recovery.",
      "exit": "Measured outcomes, residual risks and accountable release decision.",
      "dependencies": "R02–R09; sponsor-approved pilot scope",
      "workspace": "#assessment",
      "evidence": "docs/72-Enterprise-Architecture-Portfolio-Consolidation.md"
    }
  ]
};
const labels={documented:"Local milestone documented",review:"Review pending",planned:"Planned",blocked:"Blocked"};
const root=document.getElementById("development-roadmap");
const list=document.getElementById("roadmap-list");
const search=document.getElementById("roadmap-search");
const filter=document.getElementById("roadmap-filter");
const status=document.getElementById("roadmap-count");
const make=(tag,text,cls)=>{const n=document.createElement(tag);if(text)n.textContent=text;if(cls)n.className=cls;return n;};
const evidenceBase="https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/blob/main/";
function render(){
 const terms=search.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
 const rows=data.phases.filter(p=>(!filter.value||p.status===filter.value)&&terms.every(t=>[p.id,p.title,p.owner,p.description,p.dependencies,p.exit].join(" ").toLowerCase().includes(t)));
 list.replaceChildren();
 rows.forEach(p=>{
  const card=make("details","","roadmap-card");card.dataset.status=p.status;
  const heading=make("summary");heading.append(make("span",p.id,"roadmap-id"),make("span",p.title,"roadmap-title"),make("span",labels[p.status],"roadmap-badge"));card.append(heading);
  const body=make("div","","roadmap-detail");body.append(make("p",p.description));
  const dl=make("dl");[["Owner",p.owner],["Dependencies",p.dependencies],["Completion evidence",p.exit]].forEach(([k,v])=>{dl.append(make("dt",k),make("dd",v));});body.append(dl);
  const actions=make("div","","roadmap-links"),workspace=make("a","Open workspace"),evidence=make("a","View source evidence ↗");
  workspace.href=p.workspace;evidence.href=evidenceBase+p.evidence;evidence.target="_blank";evidence.rel="noopener noreferrer";actions.append(workspace,evidence);body.append(actions);card.append(body);list.append(card);
 });
 if(!rows.length)list.append(make("p","No phases match. Clear the filters to see the full roadmap.","roadmap-empty"));
 status.textContent=rows.length+" of "+data.phases.length+" phases shown";
}
const metrics=document.getElementById("roadmap-metrics");
[["20","Local milestones","Documented reference roadmap"],["10","Remaining work packages","Proposed enterprise roadmap"],["2","Reviews pending","Verification and independent review"],["1","Recorded blocker","Hosted CI account condition"]].forEach(([n,label,note])=>{
 const card=make("article");card.append(make("strong",n),make("span",label),make("small",note));metrics.append(card);
});
search.addEventListener("input",render);filter.addEventListener("change",render);
document.getElementById("roadmap-reset").addEventListener("click",()=>{search.value="";filter.value="";render();search.focus();});
document.getElementById("roadmap-export").addEventListener("click",()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
 const a=make("a");a.href=url;a.download="securecloud-development-roadmap.json";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
 document.getElementById("roadmap-export-status").textContent="Full roadmap export prepared.";
});
render();root.dataset.ready="true";
})();

