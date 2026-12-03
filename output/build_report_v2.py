from pathlib import Path
import json,math
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing,Rect,Line,String,Circle,PolyLine,Polygon

P=Path(__file__).parent
r=json.loads((P/'results.json').read_text(encoding='utf8'))
pdfmetrics.registerFont(TTFont('CN',r'C:/Windows/Fonts/simsun.ttc',subfontIndex=0))
BLUE='#28638B';ORANGE='#C27634';GRAY='#66717B';GREEN='#358276'
style=ParagraphStyle('body',fontName='CN',fontSize=11,leading=18,spaceAfter=9,wordWrap='CJK')
hs=ParagraphStyle('heading',parent=style,fontSize=16,leading=23,spaceAfter=13)
ts=ParagraphStyle('title',parent=style,fontSize=22,leading=32,alignment=1,spaceAfter=16)
ss=ParagraphStyle('small',parent=style,fontSize=9,leading=14,spaceAfter=7)
story=[];md=[]
def p(t):story.append(Paragraph(t,style));md.append(t+'\n')
def h(t):story.append(Paragraph(t,hs));md.append('## '+t+'\n')
def note(t):story.append(Paragraph(t,ss));md.append(t+'\n')
def page():story.append(PageBreak())
def label(d,x,y,t,size=10,color='#222222',anchor='start'):
 d.add(String(x,y,str(t),fontName='CN',fontSize=size,fillColor=colors.HexColor(color),textAnchor=anchor))
def table(headers,rows,widths):
 data=[[Paragraph(str(v),ss) for v in row] for row in [headers]+rows]
 t=Table(data,colWidths=widths,repeatRows=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef2')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#d9d9d9')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),4)]));story.extend([t,Spacer(1,8)])
 md.append('| '+' | '.join(headers)+' |\n| '+' | '.join(['---']*len(headers))+' |\n'+'\n'.join('| '+' | '.join(map(str,a))+' |' for a in rows)+'\n')
def bars(title,names,values,maxval=1,color=BLUE,height=185,fmt='.3f',xlabel=''):
 d=Drawing(480,height);label(d,0,height-15,title,12)
 left=140;right=435;bottom=34;top=height-42;step=(top-bottom)/len(names)
 for j in range(5):
  x=left+(right-left)*j/4;d.add(Line(x,bottom-2,x,top+3,strokeColor=colors.HexColor('#e1e5e8'),strokeWidth=.5));label(d,x,bottom-16,f'{maxval*j/4:g}',8,GRAY,'middle')
 for i,(n,v) in enumerate(zip(names,values)):
  y=top-(i+.7)*step;d.add(Rect(left,y,(right-left)*v/maxval,step*.55,fillColor=colors.HexColor(color),strokeColor=None));label(d,left-10,y+3,n,10,anchor='end');label(d,left+(right-left)*v/maxval+5,y+3,format(v,fmt),9)
 if xlabel:label(d,285,1,xlabel,9,GRAY,'middle')
 return d
def fig(d,caption):story.extend([d,Spacer(1,5)]);note(caption)

story.append(Paragraph('心脏病记录怎么分<br/>Logistic 回归与 LDA 的比较',ts));md.append('# 心脏病记录怎么分 Logistic 回归与 LDA 的比较\n')
note('第 8 讲线性模型课程作业　｜　图文修订版')
h('摘要')
p('本报告比较两种判断心脏病阳性的方法：Logistic 回归和线性判别分析（LDA）。两者都能给出患病概率，但计算思路不同。我们使用课程提供的 270 条教学记录，在其中 216 条开发记录上进行五折交叉验证，其余 54 条保留作最终测试，尚未用于评价。')
p('本次结果中，Logistic 的排序能力和概率误差表现较好，但不足以证明它在所有数据上都更好。降低分类阈值后，它能少漏掉一些阳性记录，同时会增加误报。数据中还有较多缺失值，因此本报告的结果用于课堂方法比较，不能直接作为诊断依据。')
note('关键词：心脏病分类；Logistic 回归；LDA；模型评价；漏判与误报')
h('一 我们要解决什么问题')
p('面对一份包含年龄、血压和检查结果的记录，模型能否判断它更像阳性还是阴性？本作业不仅比较分数，也关注模型为什么这样判断，以及判断错误的后果。')
d=Drawing(480,125)
for i,(a,b) in enumerate([('输入信息','年龄、血压、检查结果'),('模型输出','估计阳性的概率'),('分类决定','与阈值比较后分类')]):
 x=i*163;d.add(Rect(x,35,151,70,fillColor=colors.HexColor('#edf3f7'),strokeColor=colors.HexColor('#cad8e3'),rx=5));label(d,x+75,78,a,12,anchor='middle');label(d,x+75,54,b,9,anchor='middle')
 if i<2:d.add(Line(x+153,70,x+161,70,strokeColor=colors.HexColor(BLUE)));d.add(Polygon([x+161,70,x+157,73,x+157,67],fillColor=colors.HexColor(BLUE),strokeColor=None))
label(d,240,10,'先估计概率，再决定如何分类。这是两个步骤。',11,BLUE,'middle')
fig(d,'图 1　分析思路示意图。阈值是把概率变成类别的分界值，例如 0.5。')
p('报告重点回答三个问题：两种模型怎样得到概率；它们在这份数据上表现如何；如果更重视减少漏判，分类规则应怎样调整。')

page();h('二 两个模型是怎样判断的')
p('Logistic 回归先把各项信息合成一个评分，再把评分换成 0 到 1 之间的概率。LDA 则先了解阳性组和阴性组分别有什么特点，再判断新记录更像哪一组。')
table(['比较问题','Logistic 回归','LDA'],[['基本思路','直接学习特征与阳性概率的关系','先描述两类各自的特征分布，再计算概率'],['主要学习内容','每个输入的系数和截距','两类的均值、共同的分散与相关结构、类别比例'],['需要留意的条件','特征与 logit 之间近似线性','每类特征近似多元正态，且两类共享协方差'],['本次需要面对的问题','关系可能并非线性；系数也可能不稳定','类别变量较多，且填补值会改变分布形状']],[82,199,199])
p('这里的 logit 是对概率的一种变换。设模型合成的评分为 z，则预测概率为 p=1/(1+exp(-z))。评分越大，概率越高。这个公式不是要求你手工给每个人打分，系数是从训练数据中学出来的。')
d=Drawing(480,210);left=55;bottom=35;w=370;hh=140
for v in [0,.5,1]:
 y=bottom+hh*v;d.add(Line(left,y,left+w,y,strokeColor=colors.HexColor('#dce2e7'),strokeWidth=.5));label(d,left-9,y-3,f'{v:g}',9,anchor='end')
pts=[]
for i in range(121):
 z=-6+i*.1;pts.extend([left+w*i/120,bottom+hh/(1+math.exp(-z))])
d.add(PolyLine(pts,strokeColor=colors.HexColor(BLUE),strokeWidth=2));d.add(Line(left,bottom,left,bottom+hh,strokeColor=colors.black))
for z in [-6,-3,0,3,6]:label(d,left+(z+6)/12*w,bottom-16,str(z),9,anchor='middle')
label(d,240,193,'评分怎样变成概率',12,anchor='middle');label(d,240,1,'模型评分 z',10,anchor='middle');label(d,5,178,'阳性概率',9)
fig(d,'图 2　Logistic 的概率转换曲线。评分为 0 时，概率为 0.5；评分为 2 时，概率约为 0.88。此图说明公式关系，不是本次样本的拟合曲线。')
p('两种方法都能输出概率，也都可以形成线性分类边界。选择时要同时考虑数据是否符合假设、样本够不够、概率是否可靠，不能只看哪个分数高一点。详细公式与参数数量放在附录。')

page();h('三 数据有哪些问题 实验怎样安排')
p('本次共有 270 条记录，其中阳性 120 条、阴性 150 条。使用年龄、性别等 13 个输入，预测 heart_disease_present。标识列、来源站点和与答案直接相关的 num 列不进入模型，避免模型提前获得答案或依赖来源线索。')
fig(bars('缺失最多的五个字段',['血管计数 ca','thal 检查编码','ST 斜率 slope','空腹血糖 fbs','ST 段压低 oldpeak'],[181,151,103,25,24],270,height=200,fmt='.0f',xlabel='缺失记录数 / 共 270 条'),'图 3　缺失数量按整份 CSV 检查。ca 约有 67% 缺失，thal 约有 56% 缺失，说明部分信息并不完整。')
p('这与数据说明中“无缺失”的描述不一致，因此以实际文件为准。连续变量的缺失项用训练记录的中位数填补，类别变量用最常见类别填补。这样能让模型运行，但填补不等于找回真实检查结果，信息损失仍然存在。')
p('另有 42 条胆固醇记录为 0，可能涉及特殊编码，需要核对原始资料。本次为保持与课程示例一致，暂时保留，不能把相关系数解释成医学规律。')
table(['步骤','具体做法'],[['留出测试集','固定随机种子 2026，分层划分：216 条开发，54 条锁定测试'],['五折验证','把开发集分成五份，轮流用四份训练、一份验证'],['只用训练折处理数据','在训练折中填补缺失、标准化、编码，再处理验证折'],['汇总结果','每条开发记录都用没见过它的模型预测，合并后计算指标']],[100,380])
p('标准化让连续变量的尺度更接近；类别编码把不同类别变成 0/1 输入列。本次还加入“只按阳性比例猜测”的基线和高斯朴素贝叶斯，作为比较参照。后者也是一种先描述类别分布再计算概率的方法，但对变量关系作了更强的简化。')
note('以下成绩均来自开发集五折验证，不是最终测试成绩。预处理始终在训练折中完成，避免验证记录的信息提前进入训练。')

page();h('四 结果一 哪个模型更能区分两类')
p('先看两个问题：模型能不能把阳性排在阴性前面？给出的概率与真实结果相差多大？这两个问题分别用 AUC 和 Brier 分数观察。')
names=['Logistic 回归','LDA','高斯朴素贝叶斯','比例基线'];ms=r['metrics']
fig(bars('AUC 越高越好',names,[m['AUC'] for m in ms],height=175),'图 4A　AUC 衡量排序能力。Logistic 的 0.831 表示：随机取一条阳性和一条阴性，阳性获得更高分数的机会约为 83.1%（同分按半次计算）。它不是分类正确率。')
fig(bars('Brier 分数越低越好',names,[m['Brier'] for m in ms],maxval=.35,color=GREEN,height=175),'图 4B　Brier 分数是概率与真实 0/1 标签之间的平均平方误差。数值越低越好，但它本身不能证明概率已经充分校准。两张图的横轴含义与刻度不同。')
p('怎么看：Logistic 的 AUC 略高于 LDA，Brier 也较低。说明在这次开发集验证中，它的排序和概率误差表现较好。')
p('能得出什么：Logistic 值得作为后续验证的候选。不能得出什么：它一定比 LDA 好，或已经适合诊断。本次没有给模型差值计算不确定性区间，也没有完成外部验证。')
note('数值来自同一次五折验证的合并预测，不是五折均值，图中未绘制置信区间。比例基线各折使用不同的训练阳性比例，因此合并 AUC 为 0.496，接近随机排序的 0.5。')

page();h('五 结果二 少漏判需要付出什么代价')
p('假设预测概率达到阈值就判阳性。阈值降低，会把更多记录判成阳性，通常可以减少漏判，同时增加误报。作业规定一次漏判按五次误报计，因此总成本记为“5×漏判数＋误报数”。这只是教学设定。')
d=Drawing(480,210);left=45;bottom=37;w=390;hh=140
for n in [0,20,40,60,80,100]:
 y=bottom+hh*n/100;d.add(Line(left,y,left+w,y,strokeColor=colors.HexColor('#e1e5e8'),strokeWidth=.5));label(d,left-8,y-3,n,8,anchor='end')
for field,col,txt,xx in [('FN',ORANGE,'漏判',150),('FP',BLUE,'误报',260)]:
 pts=[]
 for i,m in enumerate(r['thresholds']):
  x=left+w*i/8;y=bottom+hh*m[field]/100;pts.extend([x,y]);d.add(Circle(x,y,2.5,fillColor=colors.HexColor(col),strokeColor=None))
 d.add(PolyLine(pts,strokeColor=colors.HexColor(col),strokeWidth=1.8));label(d,xx,192,txt,11,col)
for i in range(9):label(d,left+w*i/8,bottom-16,f'{.1*(i+1):.1f}',8,anchor='middle')
label(d,240,1,'分类阈值',10,anchor='middle');label(d,0,180,'记录数',9)
fig(d,'图 5　同一组 Logistic 预测概率，在不同阈值下的漏判与误报。橙线越低表示漏判越少；蓝线越低表示误报越少。')
table(['阈值','找到的阳性','漏判','误报','总成本'],[['0.5','62 / 96','34','23','193'],['0.1','94 / 96','2','82','92']],[65,120,80,80,135])
p('把阈值从 0.5 降到 0.1，少漏掉了 32 条阳性，但多误报了 59 条阴性。因为本作业给漏判更大的权重，总成本从 193 降为 92。')
p('所以，“少漏判”不是没有代价。阈值 0.1 时，120 条阴性中有 82 条被误报；若对应实际检查，会带来额外负担。真实使用时必须重新评估这些后果。')
note('0.1 是候选 0.1～0.9、间隔 0.1 中成本最低的值，并非所有可能阈值的全局最优值。选择和评价都使用开发集预测，最低成本可能偏乐观，仍需最终测试。阈值改变不会改变原始概率及 AUC。')

page();h('六 结果三 换一批训练记录还稳定吗')
p('为了观察训练数据变化的影响，我们从开发集划出 162 条训练记录和 54 条内部验证记录。从训练记录中有放回抽样 100 次，每次重新训练，再预测同一批内部验证记录。这里的内部验证集与锁定测试集不同。')
p('还人为增加了一列“近重复年龄”：原年龄加上一点随机噪声。目的是观察两个相似输入进入模型后，预测和系数怎样变化。')
fig(bars('同一条记录的预测概率平均波动', ['原始输入','增加近重复年龄'],[m['mean_probability_sd'] for m in r['stability']],maxval=.2,height=135,fmt='.3f',xlabel='预测概率标准差的平均值 越低表示波动越小'),'图 6　每条内部验证记录都有 100 个预测概率，先求各自的标准差，再对 54 条记录取平均。它表示重抽样波动，不是错误率。')
table(['观察项','原始输入','增加近重复年龄'],[['年龄系数的标准差','0.243','0.143'],['至少发生过一次分类翻转的记录比例','61.1%','63.0%']],[270,105,105])
p('怎么看：增加近重复年龄后，预测概率的波动相近；原年龄系数的波动反而变小。这提醒我们，加入相似变量后的表现取决于模型设置，需要通过实验观察。')
p('一个可能原因是本次 Logistic 对过大的系数有惩罚，也就是 L2 正则化，两个相似输入可能分担了年龄的信息。但这里只做了 100 次探索，没有给差值计算区间，不能把这个解释当成已证明的机制。')
h('七 结论与局限')
p('本次开发集结果支持把 Logistic 作为后续验证的候选；按作业设定的漏判代价，候选阈值为 0.1。它们分别回答“选哪种概率模型”和“怎样把概率变成分类”这两个问题。')
p('仍需注意：部分字段大量缺失，胆固醇零值含义待核对；目前只有内部验证，没有外部医院验证。系数只能说明模型中的关联，不能当成病因。后续应先核对数据，再在方案固定后进行测试集评价。')
note('后续固定方案：L2 Logistic，C=1，最多迭代 3000 次；13 项输入及相同预处理；阈值 0.1；评价 AUC、概率误差、混淆矩阵及总成本。54 条锁定测试记录尚未用于预测。')

page();h('附录 课堂问题与必要的技术细节')
p('以下内容用于对应作业要求。正文汇报时，可以先讲数据、图 4 的模型比较和图 5 的错误取舍，再根据提问展开公式。')
table(['课堂问题','回答要点'],[['为什么叫线性模型','Logistic 的 logit 是输入的线性组合；LDA 在共享协方差条件下，两类分数相减时二次项抵消，也得到线性边界。'],['两者怎样学习参数','Logistic 调整系数，使交叉熵损失加正则化惩罚尽量小。LDA 估计两类均值、共享协方差及先验，再用贝叶斯公式得到概率。'],['LDA 的假设不完全符合还能用吗','可作为候选，但要检查实际偏离及预测后果。不能只凭一次假设检验或一个分数决定去留。'],['OR 为什么不是概率倍数','OR 比较的是 p/(1-p)。若原概率为 0.2，OR=2 后概率约为 0.333，而不是 0.4。']],[125,355])
p('Logistic 的评分为 z=β<sub>0</sub>＋Σβ<sub>j</sub>x<sub>j</sub>，概率为 p=1/(1+exp(-z))。交叉熵为 -Σ[y log(p)+(1-y)log(1-p)]。LDA 假定各类输入服从均值不同、协方差相同的多元正态分布。类别指示变量并非严格高斯，因此这里需要结合结果审查这一近似。')
p('本次全水平类别编码后共 28 列：5 个连续列、23 个类别指示列。Logistic 实现中有 28 个系数及截距，但类别列有冗余。若每个类别变量删去一个参照水平，独立输入维度为 20，对应 Logistic 通常有 21 个自由参数。LDA 在该表示下有 40 个均值、210 个共享协方差元素及 1 个独立先验，共 251 个名义分布参数。它们不是分类边界的自由度，实际也可能受数据约束。')
p('如果各类协方差不同，则成为二次判别分析，名义参数量为 40＋420＋1=461，通常需要更多数据稳定估计。本次 LDA 使用默认 SVD 求解，以处理全水平编码带来的结构冗余。')
p('例如，完整开发集 Logistic 的年龄系数约为 0.305，OR 约为 1.357。其含义是：在其他输入固定和当前模型设定下，年龄增加一个训练标准差，阳性的 odds 乘以约 1.357。这不是年龄增加一岁，也不是概率增加 35.7%，更不是因果效应。')
note('补充结果：Logistic、LDA、高斯朴素贝叶斯、基线的 log loss 分别为 0.530、0.619、3.586、0.687，越低越好。Logistic 和 LDA 在阈值 0.5 时的敏感度为 0.646、0.615，特异度为 0.808、0.783。')
note('数据与复现：课程 data/heart.csv；程序 analyze.py；明细 results.json 与结果 CSV。随机种子 2026；Python 3.12；scikit-learn '+r['versions']+'。图 1、图 2 为方法示意，其余图根据本次实际结果绘制。')
note('参考资料：本周 student-worksheet.md、experiment-design.md、data/README.md 和 notebooks/linear-models-lab.ipynb；教师提供的《UCI CTG 片段分类中集成学习方法的性能与预测稳定性比较》仅参考结构与论证方式。')
def footer(c,d):c.setFont('CN',9);c.setFillColor(colors.HexColor(GRAY));c.drawCentredString(297.6,23,str(d.page))
out=P/'心脏病线性模型比较_图文易懂版.pdf'
SimpleDocTemplate(str(out),pagesize=(595.28,841.89),leftMargin=56,rightMargin=56,topMargin=40,bottomMargin=42).build(story,onFirstPage=footer,onLaterPages=footer)
(P/'心脏病线性模型比较_图文易懂版.md').write_text('\n'.join(md),encoding='utf8')
print(out)

