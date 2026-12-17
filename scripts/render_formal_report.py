"""Render the delivered Word file with installed Microsoft Word and Qt PDF."""
from pathlib import Path
import json
import win32com.client
from PySide6.QtCore import QSize
from PySide6.QtGui import QGuiApplication
from PySide6.QtPdf import QPdfDocument
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results/formal_report/rendered'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    word = win32com.client.DispatchEx('Word.Application')
    word.Visible = False
    word.DisplayAlerts = 0
    document = None
    try:
        document = word.Documents.Open(str(BASE / '实验报告_正式版.docx'), ReadOnly=True)
        document.Repaginate()
        pages = document.ComputeStatistics(2)
        document.ExportAsFixedFormat(str(OUT / 'report.pdf'), 17)
    finally:
        if document is not None:
            document.Close(False)
        word.Quit()
    app = QGuiApplication.instance() or QGuiApplication([])
    pdf = QPdfDocument()
    pdf.load(str(OUT / 'report.pdf'))
    assert pdf.pageCount() == pages
    info = []
    for index in range(pdf.pageCount()):
        size = pdf.pagePointSize(index)
        image = pdf.render(index, QSize(round(size.width() * 1.5), round(size.height() * 1.5)))
        assert image.save(str(OUT / f'page-{index + 1:02}.png'))
        path = OUT / f'page-{index + 1:02}.png'
        rgba = Image.open(path).convert('RGBA')
        background = Image.new('RGBA', rgba.size, 'white')
        background.alpha_composite(rgba)
        background.convert('RGB').save(path)
        text = pdf.getAllText(index).text()
        info.append({'page': index + 1, 'characters': len(text), 'start': text[:100], 'end': text[-100:]})
    (OUT / 'pages.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Rendered and extracted text from {pages} pages.')


if __name__ == '__main__':
    main()
