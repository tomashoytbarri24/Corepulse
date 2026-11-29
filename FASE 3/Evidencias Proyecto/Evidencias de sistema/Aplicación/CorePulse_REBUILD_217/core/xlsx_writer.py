"""Escritor mínimo de Excel (.xlsx) sin dependencias externas.

REBUILD 214: los exportes tabulares de CorePulse usan el mismo estilo que los PDF
(cabecera azul, filas alternas, números con separador de miles). Un .xlsx es un ZIP
con XML (Office Open XML); aquí solo se escribe lo necesario para que Excel,
LibreOffice y Google Sheets lo abran sin avisos.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape
import math
import re
import zipfile

# Índices de estilo (cellXfs en styles.xml).
NORMAL, HEADER, TEXT, NUMBER, TITLE, LABEL, TEXT_ALT, NUMBER_ALT, MUTED, DECIMAL, DECIMAL_ALT, LINK = range(12)

_STYLES = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="2"><numFmt numFmtId="164" formatCode="#,##0"/><numFmt numFmtId="165" formatCode="#,##0.0"/></numFmts>
<fonts count="6">
<font><sz val="10"/><color rgb="FF1E293B"/><name val="Segoe UI"/><family val="2"/></font>
<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Segoe UI"/><family val="2"/></font>
<font><b/><sz val="15"/><color rgb="FF0F172A"/><name val="Segoe UI"/><family val="2"/></font>
<font><b/><sz val="10"/><color rgb="FF1E293B"/><name val="Segoe UI"/><family val="2"/></font>
<font><i/><sz val="9"/><color rgb="FF64748B"/><name val="Segoe UI"/><family val="2"/></font>
<font><u/><sz val="10"/><color rgb="FF2563EB"/><name val="Segoe UI"/><family val="2"/></font>
</fonts>
<fills count="5">
<fill><patternFill patternType="none"/></fill>
<fill><patternFill patternType="gray125"/></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FF2563EB"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/><bgColor indexed="64"/></patternFill></fill>
<fill><patternFill patternType="solid"><fgColor rgb="FFF1F5FD"/><bgColor indexed="64"/></patternFill></fill>
</fills>
<borders count="2">
<border><left/><right/><top/><bottom/><diagonal/></border>
<border><left style="thin"><color rgb="FFDCE3EC"/></left><right style="thin"><color rgb="FFDCE3EC"/></right><top style="thin"><color rgb="FFDCE3EC"/></top><bottom style="thin"><color rgb="FFDCE3EC"/></bottom><diagonal/></border>
</borders>
<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
<cellXfs count="12">
<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf>
<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="2" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>
<xf numFmtId="164" fontId="0" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="4" fillId="0" borderId="0" xfId="0" applyFont="1"/>
<xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="165" fontId="0" fillId="3" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="top"/></xf>
<xf numFmtId="0" fontId="5" fillId="0" borderId="0" xfId="0" applyFont="1"/>
</cellXfs>
<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>'''


def _column(index):
    name = ''
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        name = chr(65 + rest) + name
    return name


_ILLEGAL = re.compile('[\x00-\x08\x0b\x0c\x0e-\x1f]')


class Sheet:
    def __init__(self, name):
        self.name = re.sub(r'[\[\]:*?/\\]', ' ', str(name))[:31] or 'Hoja'
        self.rows = []          # lista de (fila, [(valor, estilo)])
        self.widths = {}
        self.merges = []
        self.freeze_row = 0
        self.filter_range = ''
        self.heights = {}

    def add(self, cells, *, height=None):
        """Añade una fila. Cada celda es un valor o una tupla (valor, estilo)."""
        row = [c if isinstance(c, tuple) else (c, TEXT) for c in cells]
        self.rows.append(row)
        if height:
            self.heights[len(self.rows)] = height
        return len(self.rows)

    def blank(self):
        self.rows.append([])

    def table(self, headers, rows, *, number_columns=(), decimal_columns=()):
        """Tabla con cabecera azul, filas alternas y filtro automático."""
        first = self.add([(h, HEADER) for h in headers], height=30)
        for i, values in enumerate(rows):
            alt = i % 2 == 1
            cells = []
            for col, value in enumerate(values):
                if col in decimal_columns and isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells.append((value, DECIMAL_ALT if alt else DECIMAL))
                elif col in number_columns and isinstance(value, (int, float)) and not isinstance(value, bool):
                    cells.append((value, NUMBER_ALT if alt else NUMBER))
                else:
                    cells.append((value, TEXT_ALT if alt else TEXT))
            self.add(cells)
        last = len(self.rows)
        if not self.freeze_row:
            self.freeze_row = first
        self.filter_range = f'A{first}:{_column(len(headers) - 1)}{max(first, last)}'

    def _cell_xml(self, ref, value, style):
        if value is None or value == '':
            return f'<c r="{ref}" s="{style}"/>'
        if isinstance(value, bool):
            value = 'Sí' if value else 'No'
        if isinstance(value, (int, float)):
            if not math.isfinite(float(value)):
                value = 'N/A'
            else:
                return f'<c r="{ref}" s="{style}"><v>{value!r}</v></c>'
        text = escape(_ILLEGAL.sub('', str(value)))[:32000]
        return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'

    def xml(self):
        cols = ''
        if self.widths:
            cols = '<cols>' + ''.join(f'<col min="{c + 1}" max="{c + 1}" width="{w}" customWidth="1"/>'
                                      for c, w in sorted(self.widths.items())) + '</cols>'
        pane = ''
        if self.freeze_row:
            top = f'A{self.freeze_row + 1}'
            pane = (f'<pane ySplit="{self.freeze_row}" topLeftCell="{top}" activePane="bottomLeft" state="frozen"/>'
                    f'<selection pane="bottomLeft" activeCell="{top}" sqref="{top}"/>')
        rows = []
        for r, cells in enumerate(self.rows, 1):
            height = f' ht="{self.heights[r]}" customHeight="1"' if r in self.heights else ''
            body = ''.join(self._cell_xml(f'{_column(c)}{r}', v, s) for c, (v, s) in enumerate(cells))
            rows.append(f'<row r="{r}"{height}>{body}</row>')
        merges = ''
        if self.merges:
            merges = f'<mergeCells count="{len(self.merges)}">' + ''.join(f'<mergeCell ref="{m}"/>' for m in self.merges) + '</mergeCells>'
        auto = f'<autoFilter ref="{self.filter_range}"/>' if self.filter_range else ''
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
                f'<sheetViews><sheetView workbookViewId="0" showGridLines="0">{pane}</sheetView></sheetViews>'
                f'<sheetFormatPr defaultRowHeight="16"/>{cols}<sheetData>{"".join(rows)}</sheetData>'
                f'{auto}{merges}<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/>'
                '<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')


class Workbook:
    def __init__(self, title='CorePulse'):
        self.title = title
        self.sheets = []

    def sheet(self, name):
        sheet = Sheet(name)
        self.sheets.append(sheet)
        return sheet

    def save(self, path):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        n = len(self.sheets)
        content_types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                         '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                         '<Default Extension="xml" ContentType="application/xml"/>'
                         '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                         '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                         '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
                         + ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
                                   'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                                   for i in range(1, n + 1)) + '</Types>')
        root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                     '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                     '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                     '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                     '</Relationships>')
        core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/">'
                f'<dc:title>{escape(self.title)}</dc:title><dc:creator>CorePulse</dc:creator></cp:coreProperties>')
        defined = ''
        filters = [(i, s) for i, s in enumerate(self.sheets) if s.filter_range]
        if filters:
            def absolute(ref):
                letters, digits = re.match(r'([A-Z]+)(\d+)', ref).groups()
                return f'${letters}${digits}'
            defined = '<definedNames>' + ''.join(
                f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i}" hidden="1">'
                f"'{escape(s.name)}'!" + ':'.join(absolute(r) for r in s.filter_range.split(':')) +
                '</definedName>' for i, s in filters) + '</definedNames>'
        workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                    + ''.join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>'
                              for i, s in enumerate(self.sheets, 1)) + f'</sheets>{defined}</workbook>')
        rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                + ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                          f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, n + 1))
                + f'<Relationship Id="rId{n + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '</Relationships>')
        temporary = target.with_name(target.name + '.tmp')
        with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('[Content_Types].xml', content_types)
            archive.writestr('_rels/.rels', root_rels)
            archive.writestr('docProps/core.xml', core)
            archive.writestr('xl/workbook.xml', workbook)
            archive.writestr('xl/_rels/workbook.xml.rels', rels)
            archive.writestr('xl/styles.xml', _STYLES)
            for i, sheet in enumerate(self.sheets, 1):
                archive.writestr(f'xl/worksheets/sheet{i}.xml', sheet.xml())
        temporary.replace(target)
        return target
