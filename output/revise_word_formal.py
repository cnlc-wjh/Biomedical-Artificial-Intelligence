from pathlib import Path
import re,hashlib,json
from copy import deepcopy
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
P=Path(__file__).resolve().parent
d=Document(P/'心脏病线性模型比较.docx')
ref=Document(r'D:/学习/博一/ai课课件/5. Hypothesis test/统计检验与假设设计报告-吴际恒.docx')
s=d.sections[0];rs=ref.sections[0]
for a in ['page_width','page_height','top_margin','bottom_margin','left_margin','right_margin']:setattr(s,a,getattr(rs,a))
for name in ['Normal','Title','Heading 1','Heading 2','Caption']:
 st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体')
 st.paragraph_format.space_before=Pt(0);st.paragraph_format.space_after=Pt(5)
 st.paragraph_format.line_spacing=1.25
d.styles['Normal'].font.size=Pt(10.5)
d.styles['Normal'].paragraph_format.first_line_indent=Cm(.74)
for name,size in [('Title',22),('Heading 1',15),('Heading 2',12)]:
 st=d.styles[name];st.font.size=Pt(size);st.font.bold=True;st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'黑体');st.paragraph_format.first_line_indent=Cm(0);st.paragraph_format.keep_with_next=True
 d.styles[name].paragraph_format.space_before=Pt(10 if name!='Title' else 0)
d.styles['Title'].paragraph_format.space_after=Pt(14)
d.styles['Caption'].font.size=Pt(9)
d.styles['Caption'].paragraph_format.first_line_indent=Cm(0)
replacements={
'心脏病记录怎么分\nLogistic 回归与 LDA 的比较':'心脏病分类中 Logistic 回归与 LDA 的比较',
'一 我们要解决什么问题':'1 引言',
'二 两个模型是怎样判断的':'2 模型原理与选择依据',
'三 数据有哪些问题 实验怎样安排':'3 数据与实验方法',
'四 结果一 哪个模型更能区分两类':'4 模型区分能力与概率误差',
'五 结果二 少漏判需要付出什么代价':'5 分类阈值与错误代价',
'六 结果三 换一批训练记录还稳定吗':'6 重抽样下的预测与系数稳定性',
'七 结论与局限':'7 讨论与结论',
'附录 课堂问题与必要的技术细节':'附录 模型参数与补充结果',
'这里的 logit 是对概率的一种变换。设模型合成的评分为 z，则预测概率为 p=1/(1+exp(-z))。评分越大，概率越高。这个公式不是要求你手工给每个人打分，系数是从训练数据中学出来的。':'Logistic 回归将输入特征的线性组合记为 z，再通过 p=1/(1+exp(-z)) 转换为阳性概率。模型系数根据训练数据估计；z 越大，预测概率越高。概率的 logit 变换为 ln[p/(1-p)]，它与输入特征之间的线性关系是该模型的主要假设。',
'怎么看：Logistic 的 AUC 略高于 LDA，Brier 也较低。说明在这次开发集验证中，它的排序和概率误差表现较好。':'Logistic 的 AUC 为 0.831，LDA 为 0.810；对应的 Brier 分数分别为 0.172 和 0.192。Logistic 在本次开发集验证中具有较高的区分度和较小的概率误差。',
'能得出什么：Logistic 值得作为后续验证的候选。不能得出什么：它一定比 LDA 好，或已经适合诊断。本次没有给模型差值计算不确定性区间，也没有完成外部验证。':'上述结果支持将 Logistic 作为后续验证的候选模型。不过，两者 AUC 仅相差约 0.021，且本次未计算模型差值的置信区间，因此尚不足以判断差异是否稳定。对新医院或新患者的适用性仍需独立数据验证。',
'怎么看：增加近重复年龄后，预测概率的波动相近；原年龄系数的波动反而变小。这提醒我们，加入相似变量后的表现取决于模型设置，需要通过实验观察。':'增加近重复年龄后，预测概率的平均标准差由 0.122 变为 0.126，原年龄系数的标准差由 0.243 降至 0.143。两项指标的变化方向不同，说明预测稳定性与单个系数的稳定性需要分别评价。',
'以下内容用于对应作业要求。正文汇报时，可以先讲数据、图 4 的模型比较和图 5 的错误取舍，再根据提问展开公式。':'本附录列出参数规模、系数解释及补充评价指标。',
'标准化让连续变量的尺度更接近；类别编码把不同类别变成 0/1 输入列。本次还加入“只按阳性比例猜测”的基线和高斯朴素贝叶斯，作为比较参照。后者也是一种先描述类别分布再计算概率的方法，但对变量关系作了更强的简化。':'连续变量经标准化后进入模型，类别变量采用 one-hot 编码，即将不同类别表示为 0/1 指示列。除 Logistic 和 LDA 外，实验设置高斯朴素贝叶斯与比例基线作为参照。高斯朴素贝叶斯假定：给定类别后，各输入特征彼此独立，且每个特征在类内服从高斯分布；据此计算类别概率。该模型对变量关系作了较强简化，尤其对 0/1 类别指示列，高斯分布只是一种近似。',
}
for p in list(d.paragraphs):
 t=p.text
 if not t.strip() and not p._p.xpath('.//w:drawing'):
  p._element.getparent().remove(p._element);continue
 if t.startswith('第 8 讲线性模型课程作业'):
  p._element.getparent().remove(p._element);continue
 if t.startswith('参考资料：'):
  p._element.getparent().remove(p._element);continue
 if t in replacements:p.text=replacements[t]
 if p.text=='摘要':p.style='Heading 1'
 if p.style.name=='Normal':
  p.paragraph_format.first_line_indent=Cm(.74);p.paragraph_format.line_spacing=1.25;p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(5)
 if p.style.name=='Caption':
  p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.1;p.paragraph_format.space_after=Pt(7)
  if p.text.startswith('图 '):p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 if p._p.xpath('.//w:drawing'):
  p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.space_before=Pt(7);p.paragraph_format.space_after=Pt(2);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.keep_with_next=True
 for run in p.runs:
  if not run._r.xpath('.//w:drawing'):
   run.font.name='Times New Roman';run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'宋体' if p.style.name not in ['Title','Heading 1','Heading 2'] else '黑体')
 if p.text.startswith('连续变量经标准化后进入模型'):
  from docx.text.paragraph import Paragraph
  el=OxmlElement('w:p');p._p.addnext(el);np=Paragraph(el,p._parent)
  np.add_run('比例基线不使用年龄、血压等个人特征，而是给验证折中的每条记录输出相同的阳性概率，该概率等于当前训练折的阳性比例。例如，训练折中约 44% 为阳性，就统一输出约 0.44。它用于判断复杂模型是否比仅利用类别比例更有预测价值。阈值为 0.5 时，本次各折比例均低于 0.5，因此基线将全部验证记录判为阴性。')
for shape in d.inline_shapes:
 ratio=shape.height/shape.width;shape.width=Cm(15.1);shape.height=int(shape.width*ratio)
for t in d.tables:
 t.autofit=False
 widths=[c.width or 1 for c in t.rows[0].cells];total=sum(widths)
 for rowidx,row in enumerate(t.rows):
  for j,cell in enumerate(row.cells):
   cell.width=int(Cm(15.1)*widths[j]/total)
   pr=cell._tc.get_or_add_tcPr()
   for elem in list(pr):
    if elem.tag in [qn('w:shd'),qn('w:tcBorders')]:pr.remove(elem)
   b=OxmlElement('w:tcBorders')
   for side in ['top','left','bottom','right','insideH','insideV']:
    el=OxmlElement('w:'+side);el.set(qn('w:val'),'nil')
    if side=='top' and rowidx==0 or side=='bottom' and rowidx in [0,len(t.rows)-1]:
     el.set(qn('w:val'),'single');el.set(qn('w:sz'),'10' if rowidx!=0 or side=='top' else '5');el.set(qn('w:color'),'000000')
    b.append(el)
   pr.append(b)
   for p in cell.paragraphs:
    p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_before=Pt(4);p.paragraph_format.space_after=Pt(4)
    for rr in p.runs:rr.font.size=Pt(10.5);rr.bold=rowidx==0
 for col,w in zip(t.columns,widths):col.width=int(Cm(15.1)*w/total)
for p in d.paragraphs:
 if p.style.name in ['Title','Heading 1','Heading 2']:
  p.paragraph_format.keep_with_next=True
  for rr in p.runs:rr.font.size=None;rr.bold=None
# Native references with clickable video titles; no unverified authors or dates.
d.add_heading('参考文献与学习资料',level=1)
for text in ['[1] 第 8 讲课程材料：student-worksheet.md、experiment-design.md、data/README.md、notebooks/linear-models-lab.ipynb。数据文件为 data/heart.csv。','[2] 教师提供的《UCI CTG 片段分类中集成学习方法的性能与预测稳定性比较》。报告结构参考。']:
 p=d.add_paragraph(text);p.paragraph_format.first_line_indent=Cm(0)
for num,title,url in [(3,'大白话讲解：LDA（线性判别分析）','https://www.bilibili.com/video/BV1zUQ2BoE5x/'),(4,'一个视频彻底搞懂Logistic回归','https://www.bilibili.com/video/BV1zubp6iE13/')]:
 p=d.add_paragraph(f'[{num}] ');p.paragraph_format.first_line_indent=Cm(0)
 link=OxmlElement('w:hyperlink');link.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
 run=OxmlElement('w:r');rp=OxmlElement('w:rPr');font=OxmlElement('w:rFonts');font.set(qn('w:eastAsia'),'宋体');rp.append(font);run.append(rp);tx=OxmlElement('w:t');tx.text=title;run.append(tx);link.append(run);p._p.append(link);p.add_run(' [在线视频]. 哔哩哔哩. 学习参考。')
out=P/'心脏病线性模型比较_正式修订版.docx';d.save(out)
data=P.parent/'8. Linear-models/data/heart.csv'
(P/'revision_audit.json').write_text(json.dumps({'data_sha256':hashlib.sha256(data.read_bytes()).hexdigest(),'format_reference':'统计检验与假设设计报告-吴际恒.docx','figures':len(d.inline_shapes),'tables':len(d.tables),'video_links':[x.target_ref for x in d.part.rels.values() if x.reltype==RT.HYPERLINK]},ensure_ascii=False,indent=2),encoding='utf8')
print(out)

