"""Patch the user's latest DOCX without rebuilding or replacing their edits."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
from datetime import datetime
import json

BASE=Path(__file__).resolve().parents[1]
path=BASE/'SVM作业报告.docx'
audit=BASE/'.tmp/svm/report'
backup=audit/('report-before-font-fix-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.docx')
original=path.read_bytes()
backup.write_bytes(original)
with ZipFile(path) as z: files={n:z.read(n) for n in z.namelist()}
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
ns={'w':W}
def tag(s): return '{'+W+'}'+s
def child(parent,name):
    found=parent.find(tag(name))
    if found is None: found=E.SubElement(parent,tag(name))
    return found
def fonts(rpr,size):
    rf=child(rpr,'rFonts')
    rf.attrib.clear()
    for key,value in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('cs','Times New Roman'),('eastAsia','黑体'),('hint','eastAsia')]:
        rf.set(tag(key),value)
    for name in ['b','bCs']: child(rpr,name).set(tag('val'),'1')
    for name in ['sz','szCs']: child(rpr,name).set(tag('val'),str(size*2))
    color=child(rpr,'color'); color.attrib.clear(); color.set(tag('val'),'000000')

styles=E.fromstring(files['word/styles.xml'])
heading_ids={}
for style in styles.findall(tag('style')):
    name=style.find(tag('name'))
    if name is not None and name.get(tag('val'),'').lower() in ['heading 1','heading 2','heading 3']:
        level=int(name.get(tag('val'))[-1]); heading_ids[style.get(tag('styleId'))]=level
        fonts(child(style,'rPr'),{1:15,2:12,3:11}[level])
        link=style.find(tag('link'))
        if link is not None:
            target=styles.xpath('./w:style[@w:styleId=$id]',namespaces=ns,id=link.get(tag('val')))
            if target: fonts(child(target[0],'rPr'),{1:15,2:12,3:11}[level])

doc=E.fromstring(files['word/document.xml'])
body=doc.find(tag('body'))
before_text=[''.join(p.itertext()) for p in []]
title_before=''.join(body.findall(tag('p'))[0].xpath('.//w:t/text()',namespaces=ns))
counts={1:0,2:0,3:0}
for p in body.findall(tag('p')):
    ps=p.find('./'+tag('pPr')+'/'+tag('pStyle'))
    if ps is not None and ps.get(tag('val')) in heading_ids:
        level=heading_ids[ps.get(tag('val'))]; counts[level]+=1
        for r in p.findall(tag('r')): fonts(child(r,'rPr'),{1:15,2:12,3:11}[level])
        ppr=child(p,'pPr')
        fonts(child(ppr,'rPr'),{1:15,2:12,3:11}[level])

references={}
if 'word/footnotes.xml' in files:
    notes=E.fromstring(files['word/footnotes.xml'])
    for note in notes.findall(tag('footnote')):
        id_=note.get(tag('id'))
        if int(id_)>0: references[id_]=''.join(note.xpath('.//w:t/text()',namespaces=ns)).strip()
for ref in doc.xpath('//w:footnoteReference',namespaces=ns):
    id_=ref.get(tag('id')); r=ref.getparent()
    r.remove(ref)
    rp=child(r,'rPr')
    rs=rp.find(tag('rStyle'))
    if rs is not None: rp.remove(rs)
    child(rp,'vertAlign').set(tag('val'),'superscript')
    E.SubElement(r,tag('t')).text='['+id_+']'

if references:
    h=E.Element(tag('p')); hp=E.SubElement(h,tag('pPr'))
    id1=next(id_ for id_,level in heading_ids.items() if level==1)
    E.SubElement(hp,tag('pStyle')).set(tag('val'),id1)
    E.SubElement(hp,tag('pageBreakBefore'))
    r=E.SubElement(h,tag('r')); fonts(child(r,'rPr'),15)
    E.SubElement(r,tag('t')).text='参考文献'
    sect=body.find(tag('sectPr'))
    insert_at=body.index(sect) if sect is not None else len(body)
    body.insert(insert_at,h); insert_at+=1
    for id_,text in sorted(references.items(),key=lambda x:int(x[0])):
        p=E.Element(tag('p')); pp=E.SubElement(p,tag('pPr'))
        E.SubElement(pp,tag('ind')).set(tag('firstLine'),'0')
        r=E.SubElement(p,tag('r')); rp=E.SubElement(r,tag('rPr'))
        rf=E.SubElement(rp,tag('rFonts'))
        for key,val in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('eastAsia','宋体')]:rf.set(tag(key),val)
        E.SubElement(rp,tag('sz')).set(tag('val'),'21')
        E.SubElement(r,tag('t')).text='['+id_+'] '+text
        body.insert(insert_at,p);insert_at+=1
    del files['word/footnotes.xml']
    rels=E.fromstring(files['word/_rels/document.xml.rels'])
    for rel in list(rels):
        if rel.get('Type','').endswith('/footnotes'):rels.remove(rel)
    files['word/_rels/document.xml.rels']=E.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
    types=E.fromstring(files['[Content_Types].xml'])
    for node in list(types):
        if node.get('PartName')=='/word/footnotes.xml':types.remove(node)
    files['[Content_Types].xml']=E.tostring(types,xml_declaration=True,encoding='UTF-8',standalone=True)

files['word/styles.xml']=E.tostring(styles,xml_declaration=True,encoding='UTF-8',standalone=True)
files['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
assert ''.join(body.findall(tag('p'))[0].xpath('.//w:t/text()',namespaces=ns))==title_before
assert not doc.xpath('//w:footnoteReference',namespaces=ns)
for p in body.findall(tag('p')):
    ps=p.find('./'+tag('pPr')+'/'+tag('pStyle'))
    if ps is not None and ps.get(tag('val')) in heading_ids:
        for r in p.findall(tag('r')):
            rf=r.find('./'+tag('rPr')+'/'+tag('rFonts'))
            assert rf is not None and rf.get(tag('eastAsia'))=='黑体'
            assert not any('Theme' in key for key in rf.attrib)
with ZipFile(path,'w',ZIP_DEFLATED) as z:
    for n,data in files.items():z.writestr(n,data)
with ZipFile(path) as z:assert z.testzip() is None
result=dict(title_preserved=title_before,headings_corrected=counts,references_moved=len(references),
            image_count=sum(n.startswith('word/media/') for n in files),backup=str(backup))
(audit/'font-reference-fix-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
