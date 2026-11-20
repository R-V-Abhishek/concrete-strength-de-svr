# /// script
# requires-python = ">=3.11"
# dependencies = ["python-pptx==1.0.2"]
# ///
"""Adapt the supplied BMSCE PPTX in place at the object level; preserve its theme."""
from pathlib import Path
from copy import deepcopy
import json
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.enum.text import PP_ALIGN,MSO_ANCHOR
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'references/examples/stock-price-ga-lstm-presentation.pptx'
OUT=ROOT/'presentation'
P=Presentation(SOURCE)
BLUE=RGBColor(0,35,110)

def text(shape,content,size=36,align=PP_ALIGN.LEFT,bold=False,color=None):
 tf=shape.text_frame;tf.clear();tf.word_wrap=True
 tf.margin_left=Inches(.12);tf.margin_right=Inches(.12)
 tf.margin_top=Inches(.05);tf.margin_bottom=Inches(.05)
 for i,line in enumerate(content.split('\n')):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
  p.alignment=align;p.space_after=Pt(12);p.space_before=Pt(0)
  p.font.name='Times New Roman';p.font.size=Pt(size);p.font.bold=bold
  if color: p.font.color.rgb=color
  # Keep paragraphs flat and editable; discard inherited bullet markers.
  pp=p._p.get_or_add_pPr()
  for tag in ['a:buChar','a:buAutoNum','a:buBlip']:
   for node in pp.findall(tag,pp.nsmap): pp.remove(node)
  pp.append(OxmlElement('a:buNone'))
  p.text=line
 return shape

def box(s,x,y,w,h,content,size=36,align=PP_ALIGN.LEFT,bold=False,color=None):
 return text(s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)),content,size,align,bold,color)

def clear_content(s):
 # Preserve institutional chrome, original master, logo and theme.
 for j in range(len(s.shapes)-1,7,-1):
  el=s.shapes[j]._element;el.getparent().remove(el)
 if len(s.shapes)>4 and s.shapes[4].has_text_frame:text(s.shapes[4],'')

def title(s,t):
 sh=s.shapes[1];sh.left=Inches(4.3);sh.width=Inches(17);sh.top=Inches(.36);sh.height=Inches(.85)
 text(sh,t,46,PP_ALIGN.CENTER,bold=True,color=BLUE)

def body(s,t):
 clear_content(s);box(s,1.2,1.9,19.7,9,t,36)

def notes(s,t):s.notes_slide.notes_text_frame.text=t

def clone(src):
 s=P.slides.add_slide(src.slide_layout)
 for sh in list(s.shapes):sh._element.getparent().remove(sh._element)
 mapping={}
 for rel in src.part.rels.values():
  if rel.reltype.endswith('/slideLayout') or rel.reltype.endswith('/notesSlide'):continue
  mapping[rel.rId]=s.part.relate_to(rel.target_ref if rel.is_external else rel.target_part,rel.reltype,rel.is_external)
 for sh in src.shapes:
  node=deepcopy(sh._element)
  for el in node.iter():
   for k,v in list(el.attrib.items()):
    if k.startswith('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}') and v in mapping:el.set(k,mapping[v])
  s.shapes._spTree.insert_element_before(node,'p:extLst')
 return s


LIGHT=RGBColor(221,238,245)
from pptx.enum.shapes import MSO_SHAPE
def bullets(s,items,x=1.2,y=2.75,w=13.4,h=8.3,size=34,numbered=False,gap=18):
 """Real bullets (or numbers) with a bold navy lead-in per item; editable text."""
 tb=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=tb.text_frame;tf.word_wrap=True
 tf.margin_left=Inches(.12);tf.margin_right=Inches(.12);tf.margin_top=Inches(.05);tf.margin_bottom=Inches(.05)
 for i,(lead,rest) in enumerate(items):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
  p.space_after=Pt(gap);p.space_before=Pt(0);p.alignment=PP_ALIGN.LEFT
  pp=p._p.get_or_add_pPr();pp.set('marL',str(int(Inches(.55))));pp.set('indent',str(-int(Inches(.55))))
  clr=OxmlElement('a:buClr');rgb=OxmlElement('a:srgbClr');rgb.set('val','00236E');clr.append(rgb);pp.append(clr)
  if numbered:
   bu=OxmlElement('a:buFont');bu.set('typeface','Times New Roman');pp.append(bu)
   bu=OxmlElement('a:buAutoNum');bu.set('type','arabicPeriod');pp.append(bu)
  else:
   bu=OxmlElement('a:buFont');bu.set('typeface','Arial');pp.append(bu)
   bu=OxmlElement('a:buChar');bu.set('char','•');pp.append(bu)
  if lead:
   r=p.add_run();r.text=lead+' ';r.font.name='Times New Roman';r.font.size=Pt(size);r.font.bold=True;r.font.color.rgb=BLUE
  r=p.add_run();r.text=rest;r.font.name='Times New Roman';r.font.size=Pt(size);r.font.color.rgb=RGBColor(0,0,0)
 return tb
def card(s,x,y,w,h,value,label,vsize=36,lsize=24):
 sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
 sh.adjustments[0]=.12;sh.fill.solid();sh.fill.fore_color.rgb=LIGHT;sh.line.fill.background();sh.shadow.inherit=False
 tf=sh.text_frame;tf.word_wrap=True;tf.vertical_anchor=MSO_ANCHOR.MIDDLE
 tf.margin_left=tf.margin_right=Inches(.1);tf.margin_top=tf.margin_bottom=Inches(.04)
 for j,(t_,sz,b,c) in enumerate([(value,vsize,True,BLUE),(label,lsize,False,RGBColor(0,0,0))]):
  p=tf.paragraphs[0] if j==0 else tf.add_paragraph();p.alignment=PP_ALIGN.CENTER;p.space_after=Pt(0)
  r=p.add_run();r.text=t_;r.font.name='Times New Roman';r.font.size=Pt(sz);r.font.bold=b;r.font.color.rgb=c
 return sh
def cards(s,items,x=15.2,y=3.45,w=6.3,cols=1,h=2.2,gap=.3,vsize=48,lsize=24):
 cw=(w-gap*(cols-1))/cols
 for k,(v,l) in enumerate(items):
  card(s,x+(k%cols)*(cw+gap),y+(k//cols)*(h+gap),cw,h,v,l,vsize,lsize)
def panel(s,title_text,label,items,stats,glance='At a glance',cols=1,numbered=False,size=34,bw=13.4,h=2.2,vsize=48):
 """Common content pattern: heading, bulleted text on the left, key data cards on the right."""
 title(s,title_text);clear_content(s)
 box(s,1.2,1.75,13.4,.75,label,39,bold=True,color=BLUE)
 box(s,15.2,1.75,6.3,.75,glance,39,bold=True,color=BLUE)
 bullets(s,items,w=bw,size=size,numbered=numbered);cards(s,stats,cols=cols,h=h,vsize=vsize)
def link_lines(s,items,x,y,w,h,size):
 tb=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=tb.text_frame;tf.word_wrap=True
 for i,(t_,url) in enumerate(items):
  p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.space_after=Pt(12)
  r=p.add_run();r.text=t_;r.font.name='Times New Roman';r.font.size=Pt(size);r.hyperlink.address=url
 return tb

def plot(s,t,name,caption,folder='results/final'):
 title(s,t);clear_content(s)
 pic=s.shapes.add_picture(str(ROOT/folder/name), Inches(2), Inches(1.65),height=Inches(8.8))
 if pic.width>Inches(18):
  ratio=Inches(18)/pic.width;pic.width=Inches(18);pic.height=int(pic.height*ratio)
 pic.left=int((P.slide_width-pic.width)/2)
 box(s,1.2,10.5,19.7,.7,caption,24,PP_ALIGN.CENTER)
def grid(s,rows,x,y,w,widths,size=24,row_h=.9):
 """Editable table: tinted header row, Times New Roman, top-aligned wrapping cells."""
 t=s.shapes.add_table(len(rows),len(rows[0]),Inches(x),Inches(y),Inches(w),Inches(row_h*len(rows))).table
 for j,cw in enumerate(widths):t.columns[j].width=Inches(cw)
 for i,row in enumerate(rows):
  for j,v in enumerate(row):
   cell=t.cell(i,j);cell.text=v;cell.vertical_anchor=MSO_ANCHOR.MIDDLE
   cell.margin_left=cell.margin_right=Inches(.1);cell.margin_top=cell.margin_bottom=Inches(.04)
   cell.fill.solid();cell.fill.fore_color.rgb=LIGHT if i==0 else RGBColor(255,255,255)
   for para in cell.text_frame.paragraphs:para.font.name='Times New Roman';para.font.size=Pt(size);para.font.bold=i==0;para.font.color.rgb=RGBColor(0,0,0)
 return t
def figure(s,t,name,folder,width,items,y=1.7,size=28):
 """Figure centred at the top, short bulleted interpretation underneath."""
 title(s,t);clear_content(s)
 pic=s.shapes.add_picture(str(ROOT/folder/name),Inches(1),Inches(y),width=Inches(width));pic.left=int((P.slide_width-pic.width)/2)
 top=(pic.top+pic.height)/914400+.25
 bullets(s,items,x=1.3,y=top,w=19.4,h=11.2-top,size=size,gap=8)
def figpanel(s,t,name,folder,width,stats,caption,glance='Key numbers',vsize=40):
 """Figure on the left, key-number cards on the right."""
 title(s,t);clear_content(s)
 s.shapes.add_picture(str(ROOT/folder/name),Inches(1),Inches(1.75),width=Inches(width))
 box(s,15.2,1.75,6.3,.75,glance,36,bold=True,color=BLUE)
 cards(s,stats,y=2.7,h=1.85,gap=.25,vsize=vsize,lsize=22)
 box(s,1,10.4,13.6,.8,caption,22,PP_ALIGN.CENTER)

original=list(P.slides)
existing=clone(original[2]);whyde=clone(original[2]);classification=clone(original[2]);algorithm=clone(original[2]);deflow=clone(original[2])
arch=clone(original[2]);convergence=clone(original[2]);space=clone(original[2]);logwhy=clone(original[2]);ext_chart=clone(original[2]);ext_var=clone(original[2])
ard=clone(original[2]);rep=clone(original[2]);findings=clone(original[2]);future=clone(original[2]);refs=clone(original[2])
intro,nia,problem,dataset,impl,metrics,adv,lim,thanks=original[2],original[3],original[4],original[5],original[6],original[7],original[8],original[9],original[10]
final_order=[original[0],original[1],problem,intro,dataset,existing,nia,classification,whyde,algorithm,deflow,arch,impl,metrics,convergence,space,logwhy,ext_chart,ext_var,ard,rep,findings,adv,lim,future,refs,thanks]
# Sections drive the agenda, footer tags and slide-number ranges, so they cannot drift from the deck order.
SECTIONS=[('Background','Problem, optimization view, UCI dataset, existing solutions',[problem,intro,dataset,existing]),
('Why Differential Evolution','Nature-inspired algorithms, classification, why DE fits, DE operators and flowchart',[nia,classification,whyde,algorithm,deflow]),
('Experiments','Architecture and setup; Exp 1 raw features; Exp 2 ln(age); Exp 3 hyperparameter space (ARD) and replication',[arch,impl,metrics,convergence,space,logwhy,ext_chart,ext_var,ard,rep]),
('Conclusion','Key findings, advantages, limitations, future scope, references',[findings,adv,lim,future,refs])]
section_of={id(s):(k+1,name) for k,(name,_,ss) in enumerate(SECTIONS) for s in ss}
NSLIDES=len(final_order)
ids={id(P.part.related_slide(x.rId)):deepcopy(x) for x in P.slides._sldIdLst}
for node in list(P.slides._sldIdLst):P.slides._sldIdLst.remove(node)
for s in final_order:P.slides._sldIdLst.append(ids[id(s)])
for i,s in enumerate(P.slides):
 # Replace original page marker and make the footer fit within the slide.
 for sh in s.shapes:
  if not sh.has_text_frame:continue
  if '‹#›' in sh.text:text(sh,f'{i+1} / {NSLIDES}',16,PP_ALIGN.RIGHT);sh.left=Inches(18.2);sh.width=Inches(3.4)
  if 'Department of Computer Science Engineering' in sh.text:
   sh.left=Inches(5);sh.width=Inches(12);text(sh,'Department of CSE (Data Science) | AY 2026–27',16,PP_ALIGN.CENTER)
# Cover uses the original background, triangle, logo, college label and layout.
s=original[0]
sh=s.shapes[5];sh.left=Inches(4.5);sh.top=Inches(1.4);sh.width=Inches(16.3);sh.height=Inches(3.9)
text(sh,'Bio-inspired Algorithms | 23DS7BSBIO\n\nConcrete Compressive Strength Prediction\nUsing Differential Evolution–Optimized\nSupport Vector Regression',38,PP_ALIGN.CENTER,bold=True)
sh=s.shapes[1];sh.left=Inches(5.7);sh.top=Inches(5.4);sh.width=Inches(14.8);sh.height=Inches(6.2)
text(sh,'R V Abhishek (1BM23CD047) • Sushanth S (1BM23CD063)\nUllas N (1BM23CD067) • Vedantha V V (1BM23CD069)\n\nGuide: Prof. Manoj Kumar, Assistant Professor\nHOD: Dr. Shyamala G\nDepartment of CSE (Data Science), BMSCE\nAY 2026–27',30,PP_ALIGN.CENTER)
# Clean the decorative empty object that protrudes beyond the cover.
for sh in list(s.shapes):
 if sh.left<0:sh.left=0
 if sh.width>P.slide_width:sh.width=P.slide_width
 if sh.left+sh.width>P.slide_width:sh.width=P.slide_width-sh.left
s=original[1];title(s,'Table of Contents');clear_content(s)
pos={id(x):n+1 for n,x in enumerate(final_order)}
box(s,1.2,1.9,2,.8,'No.',30,bold=True,color=BLUE);box(s,3.2,1.9,15,.8,'Section and topics',30,bold=True,color=BLUE);box(s,18.2,1.9,3.4,.8,'Slides',30,bold=True,color=BLUE)
for k,(name,topics,ss) in enumerate(SECTIONS):
 y=3.0+k*1.95;a,b=pos[id(ss[0])],pos[id(ss[-1])]
 box(s,1.2,y,2,.7,str(k+1),36,bold=True,color=BLUE);box(s,3.2,y,15,.7,name,36,bold=True)
 box(s,3.2,y+.68,15,.7,topics,24);box(s,18.2,y,3.4,.7,f'{a}–{b}',36)

# Evidence used across the deck; every displayed number comes from these saved files.
data=json.loads((ROOT/'results/final/final_results.json').read_text())
frozen=data['comparison']
ext=json.loads((ROOT/'results/extension/extension_results.json').read_text())
agg={(a['feature_set'],a['method']):a for a in ext['aggregates']}
ard_res={(a['space'],a['method']):a for a in json.loads((ROOT/'results/extension2/ard_results.json').read_text())['aggregates']}
rep_all=json.loads((ROOT/'results/extension2/replication_results.json').read_text());rep_res=rep_all['summary']
rep_res['splits_de_better_validation']=sum(x['d_validation']>0 for x in rep_all['per_split'])+(rep_all['original_split']['d_validation']>0)
def_o=frozen['default_svr']['holdout']['rmse'];de_o=frozen['de']['holdout']['rmse']['mean'];rs_o=frozen['random_search']['holdout']['rmse']['mean']
de_n=agg['log_age','rand/1/bin']['holdout_rmse']['mean'];rs_n=agg['log_age','RandomSearch']['holdout_rmse']['mean'];def_n=ext['default_svr']['log_age']['holdout_metrics']['rmse']
tune_gain=100*(1-de_o/def_o);log_gain=100*(de_o-de_n)/de_o;gap=rep_res['all_splits_holdout']['mean']
v=lambda sp,m:ard_res[sp,m]['validation_rmse']['mean']

# Section 1: Background
panel(problem,'Problem Statement','Prediction task',[('Task:','predict concrete compressive strength (MPa) from seven mix ingredients and curing age.'),('Why:','laboratory strength tests need days of curing and crush the specimen; a model gives early estimates.'),('Model:','RBF Support Vector Regression; its accuracy depends on C, kernel γ and tolerance ε.'),('Question:','can Differential Evolution tune C, γ, ε better than defaults and an equally budgeted Random Search?'),('Controls:','splits, preprocessing, bounds and budgets stay fixed across methods.')],[('8','input features'),('1','target: strength (MPa)'),('3','SVR hyperparameters to tune')])
panel(intro,'Introduction to Optimization Problems','Tuning as an optimization problem',[('Objective:','minimize the five-fold development RMSE of an RBF-SVR.'),('Decision variables:','log₁₀ C, log₁₀ γ and log₁₀ ε (continuous).'),('Constraints:','fixed parameter bounds and a budget of 300 objective calls.'),('Black box:','every candidate means fitting five models; no derivatives are available.'),('Holdout:','used only to score fixed selections after tuning.')],[('3','decision variables'),('300','objective calls per run'),('5','CV folds per evaluation')])
panel(dataset,'Dataset and Preprocessing','UCI Concrete Compressive Strength [1, 2]',[('Source:','UCI Machine Learning Repository, donated by I-Cheng Yeh (1998); no missing values.'),('Inputs:','cement, slag, fly ash, water, superplasticizer, coarse and fine aggregate (kg/m³) and age (days).'),('Target:','compressive strength (MPa).'),('Duplicates:','996 unique input tuples; identical mixes share a group so they never straddle a split.'),('Validation:','five group-disjoint CV folds; StandardScaler fitted within each fold.')],[('1,030','rows'),('8','input features'),('826 / 204','development / holdout rows'),('796 / 200','development / holdout groups')],glance='At a glance',cols=2,h=2.6,vsize=40)
title(existing,'Existing Solutions on This Dataset');clear_content(existing)
grid(existing,[['Study','Approach','Reported (from the abstract)'],
 ['Yeh, 1998 [2]','Artificial neural network; origin of the dataset','Showed ANNs can model high-performance concrete strength'],
 ['Cheng, Chou, Roy & Wu, 2012 [3]','Fuzzy logic + weighted SVM, tuned by a fast messy genetic algorithm (EFSIMT)','Better than plain SVM, comparable to a back-propagation network; 1,030 samples'],
 ['Erdal, 2013 [4]','Two-level and hybrid ensembles of decision trees','Tree ensembles for high-performance concrete strength'],
 ['Chou, Tsai, Pham & Lu, 2014 [5]','Benchmark of machine-learning models incl. ANN and SVM','Multi-nation concrete strength data'],
 ['Feng et al., 2020 [6]','AdaBoost ensemble of weak learners','R² above 0.95 on average (10-fold CV, 1,030 samples)']],1.3,1.85,19.3,[4.6,7.6,7.1],size=25,row_h=1.05)
bullets(existing,[('Gap:','evolutionary SVM tuning exists (GA in [3]), but no equal-budget check against Random Search.'),('Caution:','published scores use different splits and protocols, so they are not directly comparable with ours.')],x=1.3,y=8.6,w=19.3,h=2.6,size=28,gap=8)

# Section 2: Why Differential Evolution
panel(nia,'What are Nature-Inspired Algorithms?','Nature-inspired search',[('Idea:','search methods motivated by biological, collective or physical processes.'),('Mechanism:','a population explores candidates; measured fitness guides the updates.'),('Genetic Algorithm:','selection, crossover and mutation.'),('Differential Evolution:','mutation from population-vector differences.'),('Particle Swarm:','individual and social search information.'),('Caveat:','no gradient is required, but performance depends on task and controls.')],[('0','gradients required'),('1','population of candidates'),('1','fitness: CV RMSE')])
panel(classification,'Classification of Nature-Inspired Algorithms','Algorithm families',[('Evolutionary:','Genetic Algorithms and Differential Evolution.'),('Swarm:','Particle Swarm Optimization and Ant Colony Optimization.'),('Physical process:','Simulated Annealing.'),('Implemented:','DE/rand/1/bin, plus current-to-best/1 and jDE variants.'),('Comparator:','Random Search with an equal tuning budget.'),('Background only:','GA, PSO, ACO and SA are not measured baselines.')],[('3','families covered'),('3','DE variants run'),('1','comparator: Random Search')])
title(whyde,'Why Differential Evolution for This Problem?');clear_content(whyde)
grid(whyde,[['What our problem needs','How DE meets it','Typical alternative'],
 ['Continuous, real-valued: log₁₀ C, γ, ε','Operates on real vectors directly; no encoding [7]','Classic GA encodes genes as bits or discrete values'],
 ['Black-box CV objective, no gradient','Needs only fitness values; objective need not be differentiable [8]','Gradient descent is not applicable'],
 ['Variables of different sensitivity','Step F·(xᵣ₂ − xᵣ₃) scales itself to the population spread','GA mutation size or PSO velocity limits are set by hand'],
 ['Expensive calls: 5 SVR fits each','Three controls (NP, F, CR); greedy one-to-one selection keeps the best','PSO: w, c₁, c₂, v_max; GA: selection, crossover, mutation rates'],
 ['One broad good region (Exp 1)','Suited to one or few minima; converges faster than conventional EAs [8]','Random Search keeps sampling uniformly']],1.3,1.85,19.3,[5.6,7.4,6.3],size=25,row_h=1.05)
bullets(whyde,[('Caveats [8]:','DE can need many evaluations and need not find the global optimum, so every search gets 300 calls and is tested against equal-budget Random Search.')],x=1.3,y=9.0,w=19.3,h=2.2,size=28,gap=8)
panel(algorithm,'Differential Evolution: Explicit Operators','DE/rand/1/bin',[('Initialize:','15 candidates uniformly within the log bounds.'),('Donors:','three distinct vectors, all excluding the current target.'),('Mutate:','v = xᵣ₁ + 0.8(xᵣ₂ − xᵣ₃), clipped to bounds.'),('Crossover:','binomial at 0.9; one mutant coordinate is forced.'),('Evaluate:','mean development CV RMSE of the trial.'),('Select:','keep the trial if no worse; updates deferred to generation end.'),('Stop:','after exactly 300 objective calls; no hidden polishing.')],[('F = 0.8','mutation weight'),('CR = 0.9','crossover rate'),('15','population size'),('300','objective calls per seed')],glance='Settings',numbered=True,size=30,h=1.75,vsize=40)
title(deflow,'DE Flowchart (as Implemented)');clear_content(deflow)
deflow.shapes.add_picture(str(ROOT/'report/assets/de-flowchart-wide.png'),Inches(.9),Inches(2.1),width=Inches(20.2))
for k,(val,l) in enumerate([('Per generation','15 trial candidates; donors from the frozen generation'),('Acceptance','greedy: trial replaces target if no worse'),('Budget','15 + 19 generations × 15 trials = 300 calls per seed')]):card(deflow,1.0+k*6.9,8.0,6.5,2.6,val,l,36,26)

# Section 3: Experiments
plot(arch,'System Architecture: Data to Evidence','architecture.png','Shared by all experiments: Exp 2 changes only the features, Exp 3 only the search space and splits.','report/assets')
panel(impl,'Implementation and Results','Three experiments, one pipeline',[('Pipeline:','StandardScaler → RBF-SVR; fitness = mean 5-fold group CV RMSE.'),('Exp 1, raw features:',f'default vs Random Search vs DE; tuning cuts RMSE {tune_gain:.0f}%.'),('Exp 2, ln(age):',f'same three methods; DE {de_o:.2f} → {de_n:.2f} MPa.'),('Exp 3, hyperparameter space:',f'10-D ARD kernel and five new splits; DE edge ≈ {gap:.2f} MPa.'),('Fairness:','equal budgets, same seeds; holdout scored once after selection.')],[('15','population'),('0.8 / 0.9','F / CR'),('300','calls incl. initialization'),('5','optimizer seeds'),('[−2, 4]','log₁₀ C bounds'),('[−5, 1]','log₁₀ γ bounds'),('[−3, 1]','log₁₀ ε bounds'),('11–55','seeds 11, 22, 33, 44, 55')],glance='DE configuration',cols=2,h=1.7,vsize=34,size=32)
s=metrics;title(s,'Exp 1 · Performance Metrics and Benchmarking');clear_content(s)
box(s,1.2,1.7,19.7,1,'Raw features. Same 204 holdout rows; tuned values are mean ± sample SD over five seeds.',30)
rows=[['Model','RMSE (MPa)','MAE (MPa)','R²']]
for key,label in [('default_svr','Default SVR'),('random_search','Random Search–SVR'),('de','DE–SVR')]:
 h=data['comparison'][key]['holdout']; vals=[f'{h[k]:.4f}' if key=='default_svr' else f"{h[k]['mean']:.4f} ± {h[k]['std']:.4f}" for k in ['rmse','mae','r2']];rows.append([label,*vals])
table=grid(s,rows,1.3,3.0,19.3,[7.5,4.5,4.3,3],size=28,row_h=.85)
bullets(s,[('Improvement:',f'DE reduces RMSE by about {tune_gain:.1f}% relative to default SVR.'),('Gap:',f'DE and Random Search differ by only {abs(rs_o-de_o):.4f} MPa (about 0.1%).'),('Takeaway:','tuning helps a lot; the two searches are essentially equivalent on raw features.')],x=1.3,y=7.1,w=19.3,h=3.8,size=34)
plot(convergence,'Exp 1 · Validation Convergence','convergence.png','Best-so-far CV RMSE, five seeds per method; both settle near 5.9 MPa within about 60 of 300 calls.')
plot(space,'Exp 1 · Where Each Search Looked','search_space.png','1,500 candidates per method: DE concentrates in the good region; Random Search stays uniform.','report/assets')
figure(logwhy,'Exp 2 · Why Log-Transform Age?','eda_age_strength.png','report/assets',17,[('Observation:','strength rises steeply over the first 28 days, then flattens: roughly logarithmic in age.'),('Change:','replace age with ln(age); everything else as in Exp 1. Chosen from a development-only probe (CV 5.85 → 4.97 MPa).')])
figpanel(ext_chart,'Exp 2 · Results with ln(age)','representation_comparison.png','report/assets',13.4,[(f'−{log_gain:.1f}%','DE holdout RMSE vs raw features'),(f"R² {agg['log_age','rand/1/bin']['holdout_r2']['mean']:.3f}",f"DE with ln(age); {frozen['de']['holdout']['r2']['mean']:.3f} raw"),(f'{rs_n-de_n:.2f} MPa','DE below Random Search'),(f'{def_o:.2f} → {def_n:.2f}','default SVR also improves')],'Holdout RMSE, mean ± SD over five seeds; raw bars are the Exp 1 results.')
figure(ext_var,'Exp 2 · DE Variant Ablation','de_variants.png','report/assets',18,[('Result:','rand/1/bin, current-to-best/1 and self-adaptive jDE land within seed spread of each other; extra water ratios help only slightly.'),('Implication:','the input representation mattered far more than the DE variant.')],size=26)
figure(ard,'Exp 3a · ARD Kernel: 10-D Hyperparameter Space','ard_comparison.png','report/assets',19,[('Idea:','one γ per input (8) plus C and ε = 10 hyperparameters; 1,500 calls, DE population 50.'),('Result:',f"Random Search degrades in 10-D (validation {v('shared','RandomSearch'):.2f} → {v('ard','RandomSearch'):.2f}), DE holds ({v('shared','rand/1/bin'):.2f} → {v('ard','rand/1/bin'):.2f}); ARD gives no accuracy gain.")],size=26)
figure(rep,'Exp 3b · Replication on Five New Splits','replication_gap.png','report/assets',17.5,[('Result:',f"DE has lower validation RMSE on {rep_res['splits_de_better_validation']}/{rep_res['splits_total']} splits and lower holdout RMSE on {rep_res['splits_de_better_holdout']}/{rep_res['splits_total']}; mean holdout gap {gap:.2f} MPa (SD {rep_res['all_splits_holdout']['sd']:.2f})."),('Caveat:','the splits overlap, so this is descriptive; no significance claim.')],size=26)

# Section 4: Conclusion
panel(findings,'Key Findings','One line per experiment',[('Exp 1:',f'tuning cuts holdout RMSE {tune_gain:.1f}% ({def_o:.3f} → {de_o:.3f} MPa); DE ≈ Random Search ({abs(rs_o-de_o):.3f} MPa apart).'),('Exp 2:',f'ln(age) gives the largest gain: DE {de_o:.3f} → {de_n:.3f} MPa ({log_gain:.1f}%); DE variants are within seed spread.'),('Exp 3:','in 10-D Random Search degrades while DE does not, but ARD adds no accuracy.'),('DE vs Random Search:',f"small, consistent edge ≈ {gap:.2f} MPa ({rep_res['splits_de_better_holdout']} of {rep_res['splits_total']} splits); no significance claim."),('Why DE held up:','it concentrates samples in the good region instead of sampling uniformly.')],[(f'{tune_gain:.1f}%','lower RMSE than default SVR'),(f'{log_gain:.1f}%','lower DE RMSE with ln(age)'),(f'≈{gap:.2f} MPa','DE edge over Random Search'),(f"{rep_res['splits_de_better_holdout']} of {rep_res['splits_total']}",'splits favour DE on holdout')],glance='Key numbers',cols=2,h=2.6,vsize=36,size=31)
panel(adv,'Advantages','What this approach offers',[('Transparent search:','explicit, tested DE operators for a continuous search.'),('Clear gain:','both tuned methods substantially improve default SVR.'),('Robust in higher dimension:','DE keeps its accuracy in the 10-D ARD space.'),('Leakage control:','group-aware splits and fold-local scaling.'),('Auditable budget:','equal candidate budgets for every search.'),('Reproducible:','57 passing tests, checksummed evidence, locked dependencies.')],[('57','passing tests'),('3','checksummed evidence sets'),('300','calls per search, equal'),('5','seeds per method')],glance='Evidence',cols=2,h=2.6,vsize=44)
panel(lim,'Limitations','What the evidence cannot establish',[('Data:','one public dataset; one main holdout (Exp 3b adds five overlapping splits).'),('Uncertainty:','seed SD shows optimizer variability, not dataset uncertainty.'),('DE vs Random Search:','the edge is small and untested for significance.'),('Chronology:','baseline and Random Search holdout evaluations preceded final DE evaluation.'),('Probes:','ln(age) and ARD were motivated by development-only probes.'),('Scope:','a finite search cannot prove global optimality; no field deployment is validated.')],[('1','dataset'),('204','main holdout rows'),('5','optimizer seeds'),('None','formal significance test')],glance='Scale of evidence',cols=2,h=2.6,vsize=44)
panel(future,'Future Scope','Next experiments',[('External data:','evaluate a frozen model on external laboratory data.'),('Splits:','non-overlapping outer splits or nested group cross-validation.'),('DE controls:','test settings systematically under matched budgets.'),('Other optimizers:','add PSO or GA under the same equal-budget protocol.'),('Uncertainty:','study age-stratified errors with a declared protocol.'),('Significance:','enough independent splits for a formal test of the DE edge.')],[('External','laboratory data'),('Nested','group cross-validation'),('Equal-budget','PSO / GA comparison'),('Declared','protocol before evaluation')],glance='Priorities',cols=2,h=2.6,vsize=32)
title(refs,'References');clear_content(refs);box(refs,1.2,1.65,19.7,.75,'Selected sources (click to open)',36,bold=True,color=BLUE)
link_lines(refs,[('[1] I.-C. Yeh, Concrete Compressive Strength, UCI Machine Learning Repository, 1998.','https://doi.org/10.24432/C5PK67'),('[2] I.-C. Yeh, Cement and Concrete Research, 28(12), 1797–1808, 1998.','https://doi.org/10.1016/S0008-8846(98)00165-3'),('[3] M.-Y. Cheng, J.-S. Chou, A. F. V. Roy and Y.-W. Wu, Automation in Construction, 28, 106–115, 2012.','https://doi.org/10.1016/j.autcon.2012.07.004'),('[4] H. I. Erdal, Engineering Applications of Artificial Intelligence, 26(7), 1689–1697, 2013.','https://doi.org/10.1016/j.engappai.2013.03.014'),('[5] J.-S. Chou, C.-F. Tsai, A.-D. Pham and Y.-H. Lu, Construction and Building Materials, 73, 771–780, 2014.','https://doi.org/10.1016/j.conbuildmat.2014.09.054'),('[6] D.-C. Feng et al., Construction and Building Materials, 230, 117000, 2020.','https://doi.org/10.1016/j.conbuildmat.2019.117000'),('[7] R. Storn and K. Price, Journal of Global Optimization, 11, 341–359, 1997.','https://doi.org/10.1023/A:1008202821328'),('[8] R. Shaji, “Differential evolution: What it is and how does it work?”, Medium, 2021.','https://medium.com/@reshma_shaji/differential-evolution-what-it-is-and-how-does-it-work-81d3415c2367'),('[9] J. Bergstra and Y. Bengio, JMLR, 13, 281–305, 2012.','https://www.jmlr.org/papers/v13/bergstra12a.html'),('[10] A. J. Smola and B. Schölkopf, Statistics and Computing, 14, 199–222, 2004.','https://doi.org/10.1023/B:STCO.0000035301.49549.88'),('[11] Project repository: code, results and report.','https://github.com/R-V-Abhishek/concrete-strength-de-svr')],1.2,2.45,19.7,8.8,26)
s=thanks;title(s,'Thank You')
for k,(val,l) in enumerate([('Tuning helps',f"DE cuts holdout RMSE {tune_gain:.1f}% versus default SVR"),('Representation matters most',f"ln(age) lowers DE RMSE by {log_gain:.1f}%"),('DE’s edge is small',f"about {gap:.2f} MPa; untested for significance")]):card(s,1.0+k*6.9,2.4,6.5,3.2,val,l,34,28)
box(s,1.2,6.5,19.6,1.1,'Questions and discussion',46,PP_ALIGN.CENTER,bold=True,color=BLUE)
box(s,1.2,7.9,19.6,1.4,'R V Abhishek • Sushanth S • Ullas N • Vedantha V V\nGuide: Prof. Manoj Kumar, Assistant Professor',26,PP_ALIGN.CENTER)
link_lines(s,[('github.com/R-V-Abhishek/concrete-strength-de-svr','https://github.com/R-V-Abhishek/concrete-strength-de-svr')],4,9.9,14,.8,28).text_frame.paragraphs[0].alignment=PP_ALIGN.CENTER
P.core_properties.title='Concrete Compressive Strength Prediction Using DE–SVR'
P.core_properties.author='R V Abhishek; Sushanth S; Ullas N; Vedantha V V'
P.core_properties.subject='Bio-inspired Algorithms AAT, 23DS7BSBIO, AY 2026–27'
P.core_properties.comments='Adapted from the supplied BMSCE presentation; original reference retained.'
# Strengthen hierarchy within the supplied layout, preserving its visual identity.
for j in range(4):
 cell=table.cell(3,j)
 for para in cell.text_frame.paragraphs:para.font.bold=True;para.font.color.rgb=BLUE
for s in final_order:
 if id(s) in section_of:
  k,name=section_of[id(s)];foot=[x for x in s.shapes if x.has_text_frame and 'AY 2026' in x.text][0]
  box(s,1.2,foot.top/914400,6.5,foot.height/914400,f'Section {k}: {name}',16,PP_ALIGN.LEFT,color=BLUE)
NOTES=['Introduce the project, the team and the guide. Story: background, why DE, three experiments, conclusion.',
'Four sections; slide ranges are computed from the deck order. Each experiment comes with its own results and figures.',
'Problem: predict strength in MPa from mix and age. SVR is a good fit for a small tabular dataset, but only when C, gamma and epsilon are tuned. Question: does DE tune them better than Random Search on an equal budget?',
'Frame tuning as optimization: three continuous log-scaled variables, a black-box objective (5-fold CV RMSE), box bounds and a fixed budget. No derivatives, which is why a population-based method is appropriate.',
'UCI dataset donated by Yeh. 1,030 rows but only 996 unique input tuples; identical mixes are grouped so they never land on both sides of a split. Source: data/processed/splits_manifest.json.',
'Prior work on this data: Yeh introduced it with ANNs; Cheng et al. used a GA to tune a fuzzy weighted SVM; ensembles and AdaBoost followed. Their scores use different splits, so we do not compare numbers directly. Our angle is a controlled, equal-budget comparison of DE against Random Search.',
'Nature-inspired algorithms in general: population, fitness, variation, selection. No gradients needed.',
'Families: evolutionary (GA, DE), swarm (PSO, ACO), physical (SA). We implement DE and its variants; Random Search is the measured comparator.',
'Why DE: our variables are continuous and real-valued, the objective is a black box, variables differ in sensitivity, and each call is expensive. DE works on real vectors natively, its difference-vector step self-scales, it has only NP, F, CR to set, and greedy selection never loses the best. From the Medium article [8]: no differentiability needed and faster convergence than conventional EAs, but it may need many evaluations and need not reach the global optimum. So we cap the budget and test against Random Search.',
'Explicit operators with deferred greedy selection; code in src/concrete_strength/de.py, covered by unit tests.',
'Flowchart as implemented; budget is 15 + 19 x 15 = 300 calls per seed.',
'Architecture shared by every experiment: data audit, group splits, development-only optimization, then one holdout evaluation.',
'Implementation: one pipeline and three experiments. The DE configuration on the right is fixed for Exp 1 and Exp 2; Exp 3 uses 1,500 calls and population 50 in 10-D.',
'Exp 1 results from results/final/final_results.json. Both tuned methods are about 37% better than default; DE and Random Search are 0.008 MPa apart: equivalent on raw features.',
'Convergence: both methods drop quickly and plateau near 5.9 MPa CV RMSE. With only three variables, Random Search is already a strong baseline.',
'Where each search sampled. DE concentrates in the good region at high C, moderate gamma; Random Search keeps sampling uniformly. This explains why DE scales better in Exp 3.',
'Exp 2 motivation: strength vs age is roughly logarithmic, so the model was spending capacity on a nonlinear transform. ln(age) was chosen after a development-only probe; the protocol was pre-registered (docs/protocol-extension.md).',
'Exp 2 results: every method improves; DE goes from 6.225 to 4.840 MPa. This is the largest single improvement in the project. Source: results/extension/extension_results.json.',
'DE variants (current-to-best/1, jDE) give the same accuracy within seed spread at the same budget; representation mattered far more than the DE variant.',
'Exp 3a: ARD gives each input its own gamma, a 10-D search space. Random Search degrades in 10-D, DE does not, but ARD does not beat a shared gamma. Source: results/extension2/ard_results.json.',
'Exp 3b: repeat the ln(age) DE vs Random Search comparison on five new outer splits. DE is better on validation on 6/6 and on holdout on 5/6; the average edge is about 0.12 MPa. Splits overlap, so this is descriptive only.',
'Summary: tuning helps a lot, representation helps most, and DE has a small but consistent edge that grows with dimension.',
'Advantages of the approach and its evidence trail.',
'Limitations: single dataset, overlapping splits, no significance test, probe-motivated experiments.',
'Future scope: external data, nested CV, systematic DE controls, equal-budget PSO/GA comparison.',
'References; prior-work numbers are quoted from the abstracts. Full bibliography in the report.',
'Close with the three messages and invite questions. Repository link on slide.']
assert len(NOTES)==NSLIDES
for s,n in zip(final_order,NOTES):notes(s,n)
# Source background rectangles overshoot by a few points; fit them to the canvas.
for s in P.slides:
 bg=s.shapes[0]
 bg.left=0;bg.top=0;bg.width=P.slide_width;bg.height=P.slide_height
P.save(OUT/'concrete-strength-de-svr-presentation.pptx')
# Reusable PowerPoint: same exact masters, slide size, theme and institutional chrome.
T=Presentation(OUT/'concrete-strength-de-svr-presentation.pptx')
text(T.slides[0].shapes[5],'[Course Name] | [Course Code]\n\n[Project Title]\n[Project Subtitle]',38,PP_ALIGN.CENTER,bold=True)
text(T.slides[0].shapes[1],'[Student One (USN)] • [Student Two (USN)]\n[Student Three (USN)] • [Student Four (USN)]\n\nGuide: [Name], [Designation]\nHOD: [Name]\nDepartment of CSE (Data Science), BMSCE\nAY [Academic Year]',30,PP_ALIGN.CENTER)
for i,s in enumerate(T.slides):
 for sh in s.shapes:
  if sh.has_table:
   for row in sh.table.rows:
    for cell in row.cells:cell.text='[Value]'
  elif sh.has_text_frame:
   if sh==s.shapes[1] and i>0:continue
   if i==0:continue
   elif i>0 and sh.top>Inches(1.5) and sh.top<Inches(11.3):text(sh,'[Replace with project-specific content and evidence]',32)
   elif 'AY 2026' in sh.text:text(sh,'Department of CSE (Data Science) | [Academic Year]',16,PP_ALIGN.CENTER)
  elif sh.shape_type==13 and sh.top>Inches(1.5):
   el=sh._element;el.getparent().remove(el)
 notes(s,'Reusable BMSCE template. Replace topic-specific headings, all placeholders, evidence and notes before submission. Preserve institutional branding; confirm current faculty and academic details.')
T.core_properties.title='BMSCE Academic Presentation Template';T.core_properties.author='BMSCE Academic Templates';T.core_properties.subject='Reusable project presentation'
T.save(OUT/'bmsce-presentation-template.pptx')
print(f'Wrote {len(P.slides)} project slides and reusable presentation template.')
