from pathlib import Path
import runpy,re,subprocess
from reportlab.platypus import SimpleDocTemplate,Paragraph,Table,PageBreak
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parent
QA=ROOT/'word_qa';QA.mkdir(exist_ok=True)
captured=[]
old=SimpleDocTemplate.build
SimpleDocTemplate.build=lambda self,story,**kwargs: captured.extend(story)
runpy.run_path(str(ROOT/'build_report_v2.py'))
SimpleDocTemplate.build=old
doc=Document();sec=doc.sections[0]
sec.page_width=Cm(21);sec.page_height=Cm(29.7)
sec.top_margin=Cm(1.7);sec.bottom_margin=Cm(1.7);sec.left_margin=Cm(1.95);sec.right_margin=Cm(1.95)
for name in ['Normal','Title','Heading 1','Caption']:
 s=doc.styles[name];s.font.name='Times New Roman';s._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体');s.font.color.rgb=RGBColor(0,0,0)
 s.paragraph_format.space_after=Pt(7)
doc.styles['Normal'].font.size=Pt(11)
doc.styles['Normal'].paragraph_format.line_spacing=1.25
doc.styles['Title'].font.size=Pt(22)
doc.styles['Heading 1'].font.size=Pt(16)
doc.styles['Heading 1'].paragraph_format.space_before=Pt(7)
doc.styles['Caption'].font.size=Pt(9)
doc.styles['Caption'].paragraph_format.line_spacing=1.1
def clean(t):return re.sub('<[^>]+>','',t.replace('<br/>','\n')).replace('&amp;','&')
def rich(p,t):
 for bit in re.split(r'(<sub>.*?</sub>)',t):
  if bit.startswith('<sub>'):
   p.add_run(clean(bit)).font.subscript=True
  else:p.add_run(clean(bit))
fig=0
for obj in captured:
 if isinstance(obj,Paragraph):
  sty='Title' if obj.style.name=='title' else 'Heading 1' if obj.style.name=='heading' else 'Caption' if obj.style.name=='small' else 'Normal'
  p=doc.add_paragraph(style=sty);rich(p,obj.text)
  if sty=='Title':p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  if '连续变量的缺失项用训练记录的中位数填补' in p.text:
   doc.add_paragraph('“最常见类别”按每一列分别统计，只计算当前训练折中已有值的出现次数，不计缺失项。例如，“是否运动后胸痛”在训练折中有 100 条“否”、55 条“是”，就用“否”填补训练折和本轮验证折的缺失项。下一轮换了训练记录，要重新统计；不能先用全部 270 条记录确定填补值。')
  if '分层划分' in p.text:pass
 elif isinstance(obj,Table):
  vals=obj._cellvalues;t=doc.add_table(rows=0,cols=len(vals[0]));t.autofit=False
  widths=obj._colWidths
  for col,w in zip(t.columns,widths):col.width=Cm(w/sum(widths)*17.1)
  for i,row in enumerate(vals):
   cells=t.add_row().cells
   for cell,w,item in zip(cells,widths,row):
    cell.width=Cm(w/sum(widths)*17.1)
    para=cell.paragraphs[0];para.paragraph_format.line_spacing=1.05;para.paragraph_format.space_after=Pt(3);para.paragraph_format.space_before=Pt(3)
    rich(para,item.text if isinstance(item,Paragraph) else str(item))
    for run in para.runs:run.font.size=Pt(9)
    tcPr=cell._tc.get_or_add_tcPr();borders=OxmlElement('w:tcBorders')
    for edge in ['top','left','bottom','right']:
     e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');borders.append(e)
    tcPr.append(borders)
    if i==0:
     sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E8EEF2');tcPr.append(sh)
   rowPr=t.rows[-1]._tr.get_or_add_trPr();rowPr.append(OxmlElement('w:cantSplit'))
   if i==0:rowPr.append(OxmlElement('w:tblHeader'))
  doc.add_paragraph().paragraph_format.space_after=Pt(0)
 elif isinstance(obj,Drawing):
  fig+=1;pdf=QA/f'figure-{fig}.pdf';renderPDF.drawToFile(obj,str(pdf))
  pop=Path('C:/Users/吴际恒/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
  subprocess.run([str(pop),'-singlefile','-r','220','-png',str(pdf),str(QA/f'figure-{fig}')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  p=doc.add_paragraph();p.paragraph_format.space_after=Pt(1);p.paragraph_format.keep_with_next=True
  p.add_run().add_picture(str(QA/f'figure-{fig}.png'),width=Cm(17))
 elif isinstance(obj,PageBreak):doc.add_page_break()
# Explain split explicitly near its first substantive appearance.
for p in doc.paragraphs:
 if p.text.startswith('本次共有 270 条记录'):
  q=OxmlElement('w:p');p._p.addnext(q)
  from docx.text.paragraph import Paragraph as WParagraph
  para=WParagraph(q,p._parent)
  para.add_run('270 条是全部数据，不是单独的训练集或验证集。先留出 54 条测试记录，再对剩余 216 条做五折交叉验证：每轮约 172～173 条训练、43～44 条验证。第六节稳定性实验的“162＋54”是开发集内部的另一种划分，其中的 54 条不是锁定测试集。')
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');foot._p.append(field)
path=ROOT/'心脏病线性模型比较_图文易懂版.docx';doc.save(path)
print(path)
print('Figures:',fig,'Tables:',len(doc.tables),'Paragraphs:',len(doc.paragraphs))
