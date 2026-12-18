"""Rebuild the printable portfolio with ReportLab and committed synthetic screenshots."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/SecureCloud-AI-Enterprise-Portfolio-2026-12-18.pdf'
SHOTS=ROOT/'evidence/screenshots/current'
W,H=A4
NAVY=HexColor('#102d44')
TEAL=HexColor('#087d87')
INK=HexColor('#213c51')
MUTED=HexColor('#526b7b')
PALE=HexColor('#edf5f7')
LINE=HexColor('#d1e1e7')
c=canvas.Canvas(str(OUT),pagesize=A4)
c.setTitle('SecureCloud AI | Enterprise Architecture Portfolio')
c.setAuthor('Shah Hussain Bangash')

def para(text,x,y,width,size=11,color=INK,bold=False,leading=None):
    p=Paragraph(text,ParagraphStyle('p',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=leading or size*1.42,textColor=color))
    _,h=p.wrap(width,H)
    p.drawOn(c,x,y-h)
    return y-h

def label(s,x,y,color=TEAL):
    c.setFillColor(color);c.setFont('Helvetica-Bold',10);c.drawString(x,y,s)

def begin(n,title,sub):
    c.setFillColor(NAVY);c.rect(0,H-120,W,120,fill=1,stroke=0)
    label('SECURECLOUD AI  /  ARCHITECTURE PORTFOLIO',36,H-33,HexColor('#74d4d6'))
    para(title,36,H-45,W-72,25,white,True,29)
    para(sub,36,H-84,W-72,10,HexColor('#d5e7ed'))
    c.setStrokeColor(LINE);c.line(36,43,W-36,43)
    para('18 December 2026  |  Synthetic local reference  |  Shah Hussain Bangash',36,33,W-90,9,MUTED)
    c.setFillColor(MUTED);c.setFont('Helvetica',9);c.drawRightString(W-36,22,str(n))

def panel(x,y,w,h,title,body):
    c.setFillColor(PALE);c.setStrokeColor(LINE);c.roundRect(x,y-h,w,h,9,fill=1,stroke=1)
    yy=para(title,x+13,y-13,w-26,13,TEAL,True)
    para(body,x+13,yy-6,w-26,10)

def screenshot(name,x,y,w):
    im=ImageReader(str(SHOTS/name)); iw,ih=im.getSize(); h=w*ih/iw
    c.drawImage(im,x,y-h,width=w,height=h,mask='auto')
    c.setStrokeColor(LINE);c.rect(x,y-h,w,h,fill=0,stroke=1)
    return y-h

begin(1,'Secure Cloud Infrastructure & AI','Enterprise solution architecture  /  Portfolio evidence')
y=para('One workspace for infrastructure planning, service lifecycle, governance and AI assurance.',36,H-144,W-72,20,NAVY,True)
y=para('A local reference demonstrating how fictional enterprise records can support evidence review, documented decisions and executive reporting. No live infrastructure or production administration.',36,y-12,W-72,11)
cell=(W-84)/3
for i,(n,title) in enumerate([('11','Conceptual domains'),('27','Requirement references'),('163/163','Automated tests')]):
    x=36+i*(cell+6);c.setFillColor(PALE);c.roundRect(x,y-91,cell,80,8,fill=1,stroke=0)
    para(n,x+12,y-21,cell-24,24,TEAL,True)
    para(title,x+12,y-55,cell-24,10)
y-=119
label('CONCEPTUAL ARCHITECTURE',36,y)
tops=y-15
for i,(title,body) in enumerate([('Infrastructure & services','Cloud planning, FinOps, endpoint and facility service lifecycle.'),('Governance & assurance','Architecture requirements, fictional risks, identity and continuity.'),('AI & data assurance','Evidence summaries, mock response contracts and data ownership.')]):
    panel(36+i*(cell+6),tops,cell,119,title,body)
    c.setStrokeColor(TEAL);c.line(36+i*(cell+6)+cell/2,tops-119,36+i*(cell+6)+cell/2,tops-140)
c.setStrokeColor(TEAL);c.line(36+cell/2,tops-140,W-36-cell/2,tops-140)
panel(36,tops-150,W-72,74,'Executive decisions & release gates','Documented priorities, evidence status and proposed acceptance criteria.')
para('Associations represent architecture responsibilities, not deployment topology or trust boundaries. 9 requirements locally verified, 7 rehearsal-only and 11 proposed.',36,tops-237,W-72,10,MUTED)
c.showPage()

begin(2,'Professional sign-in experience','Actual Windows Edge rendering  /  1440 × 1000')
y=screenshot('signin-desktop.jpg',36,H-143,W-72)
y=para('Desktop sign-in',36,y-17,W-72,16,NAVY,True)
y=para('Data-center imagery, clear form hierarchy and fictional demonstration credentials are visible. The form is a visual entry experience, not an authentication or access-control mechanism.',36,y-8,W-72,11)
panel(36,y-16,W-72,78,'Review finding','Desktop view is populated. The separate 390 × 844 headless capture clipped content; true mobile-device verification is still required.')
c.showPage()

begin(3,'Enterprise architecture workspace','Actual Windows Edge rendering  /  1440 × 1000')
y=screenshot('overview-desktop.jpg',36,H-143,W-72)
y=para('Architecture portfolio at a glance',36,y-17,W-72,16,NAVY,True)
y=para('The current overview displays eight source-derived cards: domains, requirement references, fictional risks, service catalog, cloud examples, data catalog, deterministic checks and continuity examples.',36,y-8,W-72,11)
panel(36,y-16,W-72,91,'Walkthrough','Open the architecture map, examine generated evidence, review fictional case/draft history, then discuss governance, service ownership, FinOps and executive release gates. No production approval is implied.')
c.showPage()

begin(4,'Evidence & role alignment','What the portfolio demonstrates — and what it does not')
y=H-144
label('VERIFICATION RECORD',36,y)
for title,body in [('163/163 automated tests','Previous Linux run and owner-reported Windows result.'),('20/20 in-process report GETs','Disposable local contract verification; not external performance.'),('16/16 deterministic AI scenarios','Fixed response contract checks, not model accuracy.'),('2 populated desktop captures','2 narrow captures had right-edge clipping; no interactive acceptance.')]:
    y-=15
    y=para('<b>'+title+'</b> — '+body,36,y,W-72,11)
y-=25
label('TARGET ROLE RESPONSIBILITIES',36,y)
for title,body in [('Cybersecurity & governance','Fictional GRC, identity rehearsal, requirement traceability.'),('Physical security & EUC','Facility and endpoint lifecycle, readiness and continuity.'),('Cloud infrastructure','Multi-cloud planning, cost assumptions and service catalog.'),('AI solution architecture','Advisory-only response contracts and human-review design.'),('Architecture leadership','Executive workstreams, decision records and acceptance gates.')]:
    y-=11
    y=para('<b>'+title+'</b> — '+body,36,y,W-72,10.5)
y-=17
panel(36,y,W-72,100,'Remaining acceptance gates','Confirm narrow-layout behavior, conduct independent architecture and accessibility review, validate real identity and provider/model integration in an authorized environment, and obtain stakeholder acceptance.')
y-=116
para('Repository: github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture',36,y,W-72,9,TEAL)
c.showPage()
c.save()
print(OUT)
