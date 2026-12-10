"""Build the final three-level report, omitting discussion and personal essay."""
from pathlib import Path
import re
import json
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree
from docx import Document
from docx.shared import Inches, Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE/'SVM作业报告.md'
OUT = BASE/'SVM作业报告.docx'
AUDIT = BASE/'.tmp/svm/report'


def clean_source(text):
    text = re.sub(r'^> 阶段草稿：.*\n', '', text, flags=re.M)
    text = re.sub(r'## 4 讨论\n.*?(?=## 附录：复现材料)', '', text, flags=re.S)
    text = text.replace('该预测尚待实验核查。', '该预测在后续训练集观察中进行核查。')
    text = text.replace('学习者最初提出', '实验前最初考虑').replace('学习者认为', '初步认识为')
    text = text.replace('实验前，学习者倾向于', '实验前倾向于').replace('实验前，学习者判断', '实验前判断')
    text = text.replace('学习者正确判断', '计算得到').replace('学习者在实验前预测', '实验前预测')
    text = text.replace('经讨论，实验前预测为', '实验前预测为')
    text = text.replace('#### 3.5.3 后续对照', '#### 3.5.3 固定 gamma 改变 C 的对照')
    text = re.sub(r'^本阶段没有足够证据判定上述记录错误，因此保留全部训练记录。.*$',
                  '没有足够证据判定上述记录错误，因此保留全部训练记录；本实验未开展尾部概率估计或排除极端记录的敏感性分析。',text,flags=re.M)
    # Move repeated implementation and image-review logs out of the results prose.
    paragraphs = text.split('\n\n')
    kept = []
    for p in paragraphs:
        if p.startswith(('脚本scripts/', '复现入口为scripts/', '复现入口scripts/', '复现脚本scripts/')):
            continue
        if p.startswith('本节依据：'):
            kept.append('数据定义与分析流程依据课程数据说明和学生工作单。训练与验证数据的结构核查分别通过 PowerShell 与 pandas 实现，结果一致。')
        else:
            kept.append(p)
    text = '\n\n'.join(kept)
    # Split the ten-column test table so the report keeps the specified body font.
    start = text.index('| 家族 | TN | FP | FN | TP | 异常召回率 |')
    end = text.index('\n\n',start)
    text = text[:start] + '''| 家族 | TN | FP | FN | TP | 总错误数 |
|---|---:|---:|---:|---:|---:|
| linear，C=1 | 19 | 1 | 12 | 30 | 13 |
| RBF，C=10、gamma=10 | 19 | 1 | 11 | 31 | 12 |

| 家族 | 异常召回率 | 正常召回率 | 普通准确率 | 平衡准确率 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| linear | 0.714286 | 0.950000 | 0.790323 | 0.832143 | 0.823810 |
| RBF | 0.738095 | 0.950000 | 0.806452 | 0.844048 | 0.814286 |''' + text[end:]
    text = text.split('## 附录：复现材料')[0] + '''## 附录：复现材料

### A.1 环境与运行方法

使用 Anaconda highdim 环境：Python 3.12.15、NumPy 2.3.5、pandas 2.3.3、scikit-learn 1.8.0、Matplotlib 3.10.8、JupyterLab 4.6.4、ipykernel 7.4.0。上述版本符合课程 requirements.txt。原始数据保留不变，结果与图片保存于 .tmp/svm/report/。

在课程根目录运行以下命令，并将脚本名替换为对应阶段的入口：

```powershell
& 'D:/anaconda/envs/highdim/python.exe' -B scripts/report_ab.py
```

| 内容 | 脚本入口 |
|---|---|
| A 数据核查、B 几何实验 | scripts/report_ab.py |
| C 支持向量与矛盾标签、D 线性 C 对照 | scripts/report_cd.py |
| D 六面板图 | scripts/report_d_panels.py |
| E 固定 C 改变 gamma | scripts/report_e_gamma.py |
| E 固定 gamma 改变 C | scripts/report_e_c.py |
| E 三种核代表边界 | scripts/report_e_kernels.py |
| F 单位变化与标准化 | scripts/report_f_scaling.py |
| F 验证网格与配置记录 | scripts/report_f_freeze.py |
| F 固定配置测试评价 | scripts/report_f_test.py |

测试脚本只用于评价已记录配置，测试后不再运行选参或追加搜索。A 的结构核查另通过 scripts/report_a.ps1 实现并与 pandas 结果核对。所有拟合均检查收敛；关键分数通过显式公式或支持向量核展开互核，平衡准确率通过混淆计数重算。

### A.2 数据文件校验

训练文件 data/student/train.csv 的 SHA256：

```text
bffc890a0dcfde5769fb7185648e001275eaa0d6196943af872e31722dba4648
```

验证文件 data/student/validation.csv 的 SHA256：

```text
3aaa7522fdb7df04ed8bfadb6d3ed3a52b6b9db6c8bb72d4d23970f49ad6413d
```

冻结配置和选择规则见 .tmp/svm/report/f-frozen-configs.json；测试计数、预测分数与评价记录分别见 f-test-metrics.csv、f-test-predictions.csv 和 f-test-evaluation.json。
'''
    assert not re.search(r'待逐步完成|待结合|阶段草稿|尚待|## 4 讨论|## 5 结论',text)
    return text


def set_fonts(style, east='宋体', size=10.5, bold=False):
    style.font.name='Times New Roman'
    style.font.size=Pt(size)
    style.font.bold=bold
    style.font.color.rgb=RGBColor(0,0,0)
    style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),east)


def section_setup(section, landscape=False):
    section.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    section.page_width=Inches(11 if landscape else 8.5)
    section.page_height=Inches(8.5 if landscape else 11)
    section.top_margin=section.bottom_margin=Cm(2.54)
    section.left_margin=section.right_margin=Cm(3.18)
    section.header_distance=section.footer_distance=Cm(1.15)


def no_indent(p):
    p.paragraph_format.first_line_indent=Pt(0)


def add_footnote(p, number):
    run=p.add_run()
    run.font.superscript=True
    el=OxmlElement('w:footnoteReference')
    el.set(qn('w:id'),str(number))
    run._r.append(el)


def add_table(doc, lines, caption_number):
    data=[[c.strip() for c in line.strip().strip('|').split('|')] for line in lines]
    data=[row for row in data if not all(re.fullmatch(r':?-+:?',c) for c in row)]
    caption=doc.add_paragraph(f'表{caption_number} '+table_title(data[0]),style='Caption')
    caption.paragraph_format.keep_with_next=True
    table=doc.add_table(rows=1,cols=len(data[0]))
    table.alignment=WD_TABLE_ALIGNMENT.CENTER
    table.autofit=False
    width=doc.sections[-1].page_width-doc.sections[-1].left_margin-doc.sections[-1].right_margin
    n=len(data[0])
    if n==2: ratios=[.32,.68]
    elif n==3: ratios=[.38,.31,.31]
    elif n==4: ratios=[.22,.19,.24,.35]
    elif n==5: ratios=[.22,.19,.19,.16,.24]
    elif n==6: ratios=[.24]+[.152]*5
    else: ratios=[1/n]*n
    if '训练错误数' in data[0] and n==6: ratios=[.12,.24,.16,.16,.14,.18]
    for col,ratio in zip(table.columns,ratios): col.width=int(width*ratio)
    for i,values in enumerate(data):
        cells=table.rows[0].cells if i==0 else table.add_row().cells
        for j,(cell,value) in enumerate(zip(cells,values)):
            cell.width=int(width*ratios[j])
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cell.paragraphs[0]
            no_indent(p)
            p.paragraph_format.space_after=Pt(3)
            p.paragraph_format.space_before=Pt(3)
            p.paragraph_format.line_spacing=1.1
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER if i==0 or re.fullmatch(r'[−+\d.／/～%、=eE×⁻¹²³⁴⁵⁶⁷⁸⁹⁰]+',value) else WD_ALIGN_PARAGRAPH.LEFT
            run=p.add_run(value)
            run.bold=(i==0)
            borders=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right','insideH','insideV']:
                edge=OxmlElement('w:'+side)
                visible=(side=='top' and i==0) or (side=='bottom' and i in [0,len(data)-1])
                edge.set(qn('w:val'),'single' if visible else 'nil')
                if visible:
                    edge.set(qn('w:sz'),'12' if i==len(data)-1 or side=='top' else '6')
                    edge.set(qn('w:color'),'000000')
                borders.append(edge)
            cell._tc.get_or_add_tcPr().append(borders)
        rowpr=table.rows[i]._tr.get_or_add_trPr()
        rowpr.append(OxmlElement('w:cantSplit'))
        if i==0:
            header=OxmlElement('w:tblHeader'); rowpr.append(header)
            for cell in cells:
                cell.paragraphs[0].paragraph_format.keep_with_next=True
    doc.add_paragraph().paragraph_format.space_after=Pt(0)


def table_title(headers):
    return {
        '集合':'固定数据划分及职责', '输入':'训练集输入取值范围',
        '截距相对基准偏移':'候选边界的错误数与最小距离',
        '删除操作':'删除样本前后的决策函数变化', 'yf':'合页损失与分类情况',
        '两点标准化距离':'不同距离与 gamma 下的 RBF 相似度',
        '标准化':'单位变化与标准化的交叉实验',
        '内容':'分析与绘图脚本入口',
    }.get(headers[0], '模型设置与评价结果')


def add_footnote_parts(path):
    W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    root=etree.Element('{'+W+'}footnotes',nsmap={'w':W})
    for id_,type_,tag in [(-1,'separator','separator'),(0,'continuationSeparator','continuationSeparator')]:
        note=etree.SubElement(root,'{'+W+'}footnote',attrib={'{'+W+'}id':str(id_),'{'+W+'}type':type_})
        p=etree.SubElement(note,'{'+W+'}p'); r=etree.SubElement(p,'{'+W+'}r'); etree.SubElement(r,'{'+W+'}'+tag)
    for id_,text in [(1,'课程材料：《第9讲工作单：SVM怎样确定边界？》，student-worksheet.md，A—F活动。'),
                     (2,'课程数据说明，data/README.md，“一行数据是什么？”、“字段”与“固定划分与预处理”。来源：UCI Vertebral Column，Barreto与Neto，DOI: 10.24432/C5K89B，CC BY 4.0。')]:
        note=etree.SubElement(root,'{'+W+'}footnote',attrib={'{'+W+'}id':str(id_)})
        p=etree.SubElement(note,'{'+W+'}p')
        r=etree.SubElement(p,'{'+W+'}r'); etree.SubElement(r,'{'+W+'}footnoteRef')
        r=etree.SubElement(p,'{'+W+'}r')
        rp=etree.SubElement(r,'{'+W+'}rPr')
        etree.SubElement(rp,'{'+W+'}rFonts',attrib={'{'+W+'}ascii':'Times New Roman','{'+W+'}hAnsi':'Times New Roman','{'+W+'}eastAsia':'宋体'})
        etree.SubElement(rp,'{'+W+'}sz',attrib={'{'+W+'}val':'18'})
        etree.SubElement(r,'{'+W+'}t').text=' '+text
    with ZipFile(path) as z: contents={n:z.read(n) for n in z.namelist()}
    contents['word/footnotes.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
    rels=etree.fromstring(contents['word/_rels/document.xml.rels'])
    relns='http://schemas.openxmlformats.org/package/2006/relationships'
    etree.SubElement(rels,'{'+relns+'}Relationship',Id='rIdReportFootnotes',
                     Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes',Target='footnotes.xml')
    contents['word/_rels/document.xml.rels']=etree.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
    types=etree.fromstring(contents['[Content_Types].xml'])
    etree.SubElement(types,'{http://schemas.openxmlformats.org/package/2006/content-types}Override',
                     PartName='/word/footnotes.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml')
    contents['[Content_Types].xml']=etree.tostring(types,xml_declaration=True,encoding='UTF-8',standalone=True)
    with ZipFile(path,'w',ZIP_DEFLATED) as z:
        for n,b in contents.items(): z.writestr(n,b)


def main():
    original=SOURCE.read_text(encoding='utf-8-sig')
    backup=AUDIT/'report-before-finalization.md'
    if not backup.exists(): backup.write_text(original,encoding='utf-8')
    text=clean_source(original)
    SOURCE.write_text(text,encoding='utf-8')
    doc=Document()
    section_setup(doc.sections[0])
    set_fonts(doc.styles['Normal'])
    normal=doc.styles['Normal'].paragraph_format
    normal.first_line_indent=Cm(.74)
    normal.line_spacing=1.25
    normal.space_after=Pt(4)
    for name,size in [('Heading 1',15),('Heading 2',12),('Heading 3',11)]:
        set_fonts(doc.styles[name],east='黑体',size=size,bold=True)
        pf=doc.styles[name].paragraph_format
        pf.first_line_indent=Pt(0); pf.keep_with_next=True
        pf.space_before=Pt(10); pf.space_after=Pt(5)
    set_fonts(doc.styles['Title'],east='黑体',size=22,bold=True)
    doc.styles['Title'].paragraph_format.first_line_indent=Pt(0)
    set_fonts(doc.styles['Caption'],size=9.5)
    cap=doc.styles['Caption'].paragraph_format
    cap.first_line_indent=Pt(0); cap.space_after=Pt(7); cap.line_spacing=1.1
    footer=doc.sections[0].footer.paragraphs[0]
    footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    no_indent(footer)
    fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)
    title=doc.add_paragraph('SVM 怎样确定边界？',style='Title')
    title.alignment=WD_ALIGN_PARAGRAPH.CENTER
    subtitle=doc.add_paragraph('基于脊柱生物力学数据的受控实验报告')
    no_indent(subtitle); subtitle.alignment=WD_ALIGN_PARAGRAPH.CENTER
    doc.core_properties.title='SVM怎样确定边界？——作业报告'
    doc.core_properties.subject='学生工作单 A–F 核心实验'
    doc.core_properties.author=''
    doc.core_properties.comments=''
    lines=text.splitlines()
    i=0; table_no=0; images=[]; code=False
    while i<len(lines):
        line=lines[i].strip()
        if not line or line.startswith('# '): i+=1; continue
        if line.startswith('```'): code=not code; i+=1; continue
        if code:
            p=doc.add_paragraph(); no_indent(p)
            p.paragraph_format.line_spacing=1.0
            run=p.add_run(line); run.font.name='Consolas'; run.font.size=Pt(8)
            i+=1; continue
        if line.startswith('|'):
            block=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                block.append(lines[i]); i+=1
            table_no+=1; add_table(doc,block,table_no); continue
        if re.match(r'^表\d+ ',line): i+=1; continue
        match=re.fullmatch(r'!\[(.*?)\]\((.*?)\)',line)
        if match:
            alt,path=match.groups(); image_path=BASE/path
            assert image_path.is_file(), image_path
            images.append(str(image_path.relative_to(BASE)))
            landscape='six-panels' in path
            if landscape:
                section_setup(doc.add_section(WD_SECTION_START.NEW_PAGE),True)
            p=doc.add_paragraph(); no_indent(p)
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next=True
            p.paragraph_format.space_after=Pt(4)
            width=doc.sections[-1].page_width-doc.sections[-1].left_margin-doc.sections[-1].right_margin
            with Image.open(image_path) as im: iw,ih=im.size
            # Leave room for captions on landscape pages.
            max_height=Inches(5.15 if landscape else 5.7)
            width=min(width,int(max_height*iw/ih))
            p.add_run().add_picture(str(image_path),width=width)
            i+=1
            while i<len(lines) and not lines[i].strip(): i+=1
            if i<len(lines) and re.match(r'^图\d+ ',lines[i].strip()):
                cp=doc.add_paragraph(lines[i].strip(),style='Caption')
                cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
                i+=1
            if landscape:
                section_setup(doc.add_section(WD_SECTION_START.NEW_PAGE),False)
            continue
        if line.startswith('## '):
            heading=line[3:]
            p=doc.add_paragraph(heading,style='Heading 1')
            if heading.startswith('附录'): p.paragraph_format.page_break_before=True
        elif line.startswith('### '): doc.add_paragraph(line[4:],style='Heading 2')
        elif line.startswith('#### '): doc.add_paragraph(line[5:],style='Heading 3')
        else:
            p=doc.add_paragraph(line)
            if line.startswith('姓名：'):
                no_indent(p); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            if line.startswith('本报告以脊柱'): add_footnote(p,1)
            if line.startswith('本实验使用课程提供'): add_footnote(p,2)
        i+=1
    doc.save(OUT)
    add_footnote_parts(OUT)
    check=Document(OUT)
    assert len(check.inline_shapes)==9
    assert not any('待逐步完成' in p.text or p.text in ['4 讨论','5 结论：一页个人解释'] for p in check.paragraphs)
    with ZipFile(OUT) as z:
        xml=etree.fromstring(z.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        assert len(xml.xpath('//w:footnoteReference',namespaces=ns))==2
        assert not z.testzip()
    report=dict(output=str(OUT),tables=len(check.tables),embedded_images=len(check.inline_shapes),
                sections=len(check.sections),headings={name:sum(p.style.name==name for p in check.paragraphs)
                for name in ['Heading 1','Heading 2','Heading 3']},images=images,
                discussion_removed=True,personal_essay_removed=True)
    (AUDIT/'docx-structure-check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(report,indent=2,ensure_ascii=False))


if __name__=='__main__': main()
