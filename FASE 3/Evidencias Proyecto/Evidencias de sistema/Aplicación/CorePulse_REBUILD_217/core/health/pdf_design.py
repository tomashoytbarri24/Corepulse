"""Diseño común de los informes PDF de CorePulse (REBUILD 214).

Todos los PDF (equipo, diagnóstico, benchmark, partida y registro de problema) usan
`PdfDocument`: encabezado con logo, línea de identificación del equipo, secciones
numeradas, tablas con encabezado azul, recomendaciones con pasos e insumos,
tip profesional, fuentes y pie «Página X de Y». Se compone en HTML y se imprime
con QTextDocument para que los enlaces de tutoriales sean clicables en el PDF.
"""
from __future__ import annotations

from datetime import datetime
from html import escape
import math
import os
import platform
from pathlib import Path
import sys
from urllib.parse import quote_plus

from PySide6.QtCore import QMarginsF, QRectF, QSizeF, Qt, QUrl
from PySide6.QtGui import (QAbstractTextDocumentLayout, QColor, QFont, QFontMetrics, QImage, QPageLayout,
                           QPageSize, QPainter, QPdfWriter, QTextCursor, QTextDocument, QTextFormat)

AZUL = '#2563EB'
TINTA = '#1E293B'
TITULO = '#0F172A'
GRIS = '#64748B'
LINEA = '#DCE3EC'
FILA = '#F8FAFC'
VERDE = '#16A34A'
AMBAR = '#D97706'
ROJO = '#DC2626'

STATE_COLORS = {'ok': VERDE, 'attention': AMBAR, 'critical': ROJO}
STATE_LABELS = {'ok': 'Correcto', 'attention': 'Revisar', 'critical': 'Crítico',
                'partial': 'Parcial', 'unknown': 'Sin datos', 'na': 'Sin datos'}

# Tipos de gabinete SMBIOS (EnclosureType) más comunes.
_ENCLOSURE = {3: 'PC de escritorio', 4: 'PC de escritorio', 5: 'PC de escritorio', 6: 'Mini torre',
              7: 'Torre', 8: 'Portátil', 9: 'Notebook', 10: 'Notebook', 11: 'Dispositivo de mano',
              13: 'Todo en uno', 14: 'Notebook', 15: 'Mini PC', 16: 'Mini PC', 17: 'Servidor',
              30: 'Tablet', 31: 'Convertible', 32: 'Desmontable', 35: 'Mini PC', 36: 'Mini PC'}

_PLACEHOLDERS = ('system manufacturer', 'system product name', 'to be filled by o.e.m', 'default string',
                 'o.e.m', 'oem', 'not applicable', 'not specified', 'none', 'system version')


def _clean(value):
    text = ' '.join(str(value or '').split())
    if not text or any(text.lower().startswith(p) for p in _PLACEHOLDERS):
        return None
    return text


def system_identity() -> dict:
    """Placa base, BIOS, tipo de equipo y Windows desde el Registro (rápido, sin WMI)."""
    info = {'board': None, 'bios': None, 'formFactor': None, 'windows': None, 'source': 'Registro de Windows (SMBIOS)'}
    if os.name != 'nt':
        info['windows'] = platform.platform()
        return info
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\BIOS') as key:
            def read(name):
                try:
                    return winreg.QueryValueEx(key, name)[0]
                except OSError:
                    return None
            vendor, product = _clean(read('BaseBoardManufacturer')), _clean(read('BaseBoardProduct'))
            info['board'] = ' '.join(x for x in (vendor, product) if x) or None
            bios_vendor, bios_version, bios_date = _clean(read('BIOSVendor')), _clean(read('BIOSVersion')), _clean(read('BIOSReleaseDate'))
            bios = ' '.join(x for x in (bios_vendor, bios_version) if x)
            info['bios'] = (bios + (f' ({bios_date})' if bios_date else '')) if bios else None
            enclosure = read('EnclosureType')
            if isinstance(enclosure, int):
                info['formFactor'] = _ENCLOSURE.get(enclosure)
    except OSError:
        pass
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as key:
            def read_nt(name):
                try:
                    return winreg.QueryValueEx(key, name)[0]
                except OSError:
                    return None
            product = str(read_nt('ProductName') or '').strip()
            build = str(read_nt('CurrentBuild') or read_nt('CurrentBuildNumber') or '').strip()
            if build.isdigit() and int(build) >= 22000:
                # Windows 11 conserva «Windows 10» en ProductName por compatibilidad.
                product = product.replace('Windows 10', 'Windows 11')
            display = str(read_nt('DisplayVersion') or '').strip()
            info['windows'] = ' '.join(x for x in (product, display) if x) or None
    except OSError:
        pass
    return info


def equipment_meta(generated, first=()):
    """Línea de identificación común: datos propios del informe + equipo, placa base y Windows."""
    import platform
    identity = system_identity()
    return ([('Fecha', generated)] + list(first) + [
        ('Equipo', platform.node() or 'N/A'), ('Tipo de equipo', identity.get('formFactor') or 'N/A'),
        ('Placa base', identity.get('board') or 'N/A'), ('Windows', identity.get('windows') or 'N/A')])


def youtube_search(query: str) -> str:
    """Búsqueda de tutoriales (resultados de YouTube), no un video elegido por CorePulse."""
    return 'https://www.youtube.com/results?search_query=' + quote_plus(' '.join(str(query or '').split()))


def _logo_image():
    candidates = []
    if getattr(sys, 'frozen', False):
        candidates.append(Path(sys.executable).parent / 'CorePulse.ico')
        candidates.append(Path(getattr(sys, '_MEIPASS', '')) / 'CorePulse.ico')
    root = Path(__file__).resolve().parents[2]
    candidates += [root / 'installer' / 'CorePulse.ico', root / 'CorePulse.ico']
    for path in candidates:
        if path.is_file():
            try:
                from PySide6.QtGui import QIcon
                pixmap = QIcon(str(path)).pixmap(128, 128)
                if not pixmap.isNull():
                    return pixmap.toImage()
            except Exception:
                pass
            image = QImage(str(path))
            if not image.isNull():
                return image
    return None


def _number(value, suffix='', digits=1):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        return 'N/A'
    formatted = f'{float(value):,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')
    return f'{formatted}{suffix}'


def state_cell(state, label=None):
    """Celda de estado coloreada; un estado desconocido nunca aparece como correcto."""
    key = str(state or '').strip().lower()
    return (label or STATE_LABELS.get(key, 'Sin datos'), STATE_COLORS.get(key, GRIS))


class PdfDocument:
    """Documento PDF con el diseño del modelo; conserva la interfaz del motor anterior."""

    def __init__(self, path: Path, title: str, subtitle: str):
        self.path = Path(path)
        self.title = str(title)
        self.subtitle = str(subtitle or '')
        now = datetime.now().astimezone()
        self.generated = now.strftime('%d/%m/%Y %H:%M:%S')
        self.number = 'CP-' + now.strftime('%Y%m%d-%H%M%S')
        self.page = 1
        self._parts = []
        self._meta = None
        self._section_no = 0
        self._images = {}
        self._finished = False

    # ---------------------------------------------------------------- utilidades
    @staticmethod
    def _e(text):
        return escape(' '.join(str(text if text is not None else '').replace('\x00', ' ').split()))

    def _cell(self, value):
        if isinstance(value, tuple) and len(value) == 2:
            text, color = value
            return f'<span style="color:{color}; font-weight:600;">{self._e(text)}</span>'
        if isinstance(value, dict) and 'html' in value:
            return value['html']
        return self._e(value if value not in (None, '') else 'N/A')

    def _table_html(self, headers, rows, widths=None, *, bold_first=False):
        count = len(headers)
        widths = widths or [round(100 / count)] * count
        head = ''.join(f'<th width="{w}%" align="left">{self._e(h)}</th>' for h, w in zip(headers, widths))
        body = []
        for index, row in enumerate(rows):
            cells = list(row) + [''] * (count - len(row))
            rendered = []
            for position, cell in enumerate(cells[:count]):
                content = self._cell(cell)
                if bold_first and position == 0 and not isinstance(cell, (tuple, dict)):
                    content = f'<b>{content}</b>'
                rendered.append(f'<td valign="top">{content}</td>')
            body.append(f'<tr bgcolor="{FILA if index % 2 else "#FFFFFF"}">' + ''.join(rendered) + '</tr>')
        return (f'<table width="100%" cellspacing="0" cellpadding="6" border="1" '
                f'style="border-collapse:collapse; border-color:{LINEA};">'
                f'<thead><tr bgcolor="{AZUL}" style="color:white; font-weight:600;">{head}</tr></thead>'
                + ''.join(body) + '</table><p style="margin:0; font-size:4pt;">&nbsp;</p>')

    # ---------------------------------------------------------------- API pública
    def meta(self, rows):
        """Línea de identificación: lista de (etiqueta, valor) o (etiqueta, valor, color)."""
        self._meta = list(rows or [])

    def paragraph(self, text, *, size=10, color=TINTA, bold=False, indent=0, gap=5):
        weight = 'font-weight:600;' if bold else ''
        size_pt = max(7.5, min(12, size - 1))
        self._parts.append(f'<p style="font-size:{size_pt}pt; color:{color}; {weight} margin-left:{indent}px; '
                           f'margin-top:0px; margin-bottom:{max(2, gap)}px;">{self._e(text)}</p>')

    def section(self, title, *, minimum_content=40, numbered=True):
        if numbered:
            self._section_no += 1
            label = f'{self._section_no}. {title}'
        else:
            label = title
        self._parts.append(f'<h3 style="font-size:12pt; color:{TITULO}; margin-top:14px; margin-bottom:6px;">'
                           f'{self._e(label)}</h3>')

    def table(self, rows, *, label_width_ratio=0.31, headers=('Dato', 'Detalle')):
        first = max(18, min(60, int(label_width_ratio * 100)))
        self._parts.append(self._table_html(headers, [(a, b) for a, b in rows], [first, 100 - first], bold_first=True))

    def grid(self, headers, rows, widths=None):
        if rows:
            self._parts.append(self._table_html(headers, rows, widths))

    def cards(self, cards):
        cards = list(cards or [])[:4]
        if not cards:
            return
        width = round(100 / len(cards))
        cells = []
        for label, value, *rest in cards:
            caption = rest[0] if rest else ''
            cells.append(f'<td width="{width}%" valign="top" bgcolor="#F1F5FD">'
                         f'<span style="color:{GRIS}; font-size:7.5pt;">{self._e(label)}</span><br>'
                         f'<span style="color:{TITULO}; font-size:13pt; font-weight:700;">{self._e(value)}</span><br>'
                         f'<span style="color:{GRIS}; font-size:7.5pt;">{self._e(caption)}</span></td>')
        self._parts.append(f'<table width="100%" cellspacing="6" cellpadding="8" border="0">'
                           f'<tr>{"".join(cells)}</tr></table>')

    def recommendations(self, items, *, intro=''):
        """Tabla Componente / Acción / Pasos e insumos / Tutorial (enlace clicable)."""
        if intro:
            self.paragraph(intro, size=9, color=GRIS)
        rows = []
        for item in items or []:
            state_label, color = state_cell(item.get('state'))
            component = {'html': f'<b>{self._e(item.get("component"))}</b><br>'
                                 f'<span style="color:{color}; font-weight:600;">{self._e(state_label)}</span>'}
            steps = ''.join(f'{i}. {self._e(step)}<br>' for i, step in enumerate(item.get('steps') or [], 1))
            supplies = ''.join(f'• {self._e(x)}<br>' for x in item.get('supplies') or []) or 'Ninguno'
            detail = {'html': f'<b>Pasos:</b><br>{steps or "Revisar en CorePulse.<br>"}<br><b>Insumos:</b><br>{supplies}'}
            query = item.get('tutorial')
            link = ({'html': f'<a href="{escape(youtube_search(query))}" style="color:{AZUL};">Ver tutorial<br>relacionado</a>'}
                    if query else 'N/A')
            rows.append((component, item.get('action') or 'Revisar', detail, link))
        if rows:
            self._parts.append(self._table_html(('Componente / Alerta', 'Acción recomendada', 'Pasos e insumos', 'Tutorial'),
                                                rows, [18, 20, 48, 14]))

    def tip(self, text, source=''):
        extra = f' · {self._e(source)}' if source else ''
        self._parts.append(f'<h3 style="font-size:12pt; color:{TITULO}; margin-top:14px; margin-bottom:6px;">'
                           f'Tip profesional de hardware</h3>'
                           f'<table width="100%" cellpadding="8" cellspacing="0" border="1" '
                           f'style="border-collapse:collapse; border-color:#C7D7F5;"><tr bgcolor="#EEF4FF">'
                           f'<td><i>«{self._e(text)}»{extra}</i></td></tr></table>')

    def sources(self, rows):
        if rows:
            self.section('Parámetros y fuentes utilizadas', numbered=False)
            self.grid(('Dato', 'Fuente', 'Momento de la lectura'), rows, [30, 45, 25])

    def note(self, text):
        self._parts.append(f'<table width="100%" cellpadding="7" cellspacing="0" border="0" style="margin-top:4px;">'
                           f'<tr bgcolor="#F1F5F9"><td><span style="color:{GRIS}; font-size:8pt;">{self._e(text)}</span>'
                           f'</td></tr></table><p style="margin:0; font-size:4pt;">&nbsp;</p>')

    def _new_page(self):
        self._parts.append('<p style="page-break-before:always; margin:0;"></p>')

    def _add_image(self, image, width, height):
        name = f'grafico{len(self._images) + 1}'
        self._images[name] = image
        self._parts.append(f'<p align="center"><img src="{name}" width="{int(width)}" height="{int(height)}"></p>')

    def bar_chart(self, title, rows, *, suffix=' FPS'):
        values = [(str(label), float(value)) for label, value in (rows or [])
                  if isinstance(value, (int, float)) and not isinstance(value, bool)
                  and math.isfinite(float(value)) and float(value) >= 0]
        if not values:
            return
        self._parts.append(f'<h4 style="font-size:9pt; color:{TINTA}; margin-top:2px; margin-bottom:3px;">'
                           f'{self._e(title)}</h4>')
        scale, width, row_h = 2, 640, 26
        height = len(values) * row_h + 10
        image = QImage(width * scale, height * scale, QImage.Format.Format_ARGB32)
        image.fill(QColor('white'))
        p = QPainter(image)
        p.scale(scale, scale)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        label_w, value_w = 190, 80
        bar_w = width - label_w - value_w - 10
        maximum = max(v for _l, v in values) or 1.0
        for index, (label, value) in enumerate(values):
            top = 5 + index * row_h
            p.setFont(QFont('Segoe UI', 8))
            p.setPen(QColor(GRIS))
            metrics = QFontMetrics(p.font())
            p.drawText(QRectF(0, top, label_w - 8, row_h), Qt.AlignmentFlag.AlignVCenter,
                       metrics.elidedText(label, Qt.TextElideMode.ElideRight, label_w - 10))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#E8EEF7'))
            p.drawRoundedRect(QRectF(label_w, top + 7, bar_w, 12), 6, 6)
            p.setBrush(QColor(AZUL))
            if value:
                p.drawRoundedRect(QRectF(label_w, top + 7, max(4, bar_w * value / maximum), 12), 6, 6)
            p.setPen(QColor(TINTA))
            p.setFont(QFont('Segoe UI', 8, QFont.Weight.DemiBold))
            p.drawText(QRectF(label_w + bar_w + 8, top, value_w, row_h), Qt.AlignmentFlag.AlignVCenter,
                       _number(value, suffix, 1))
        p.end()
        self._add_image(image, width, height)

    def _header_html(self):
        meta = self._meta
        if meta is None:
            identity = system_identity()
            meta = [('Fecha', self.generated), ('Placa base', identity.get('board') or 'N/A'),
                    ('Windows', identity.get('windows') or 'N/A')]
        parts = []
        for row in meta:
            label, value = row[0], row[1]
            color = row[2] if len(row) > 2 else None
            shown = self._e(value if value not in (None, '') else 'N/A')
            if color:
                shown = f'<span style="color:{color}; font-weight:600;">{shown}</span>'
            elif shown == 'N/A':
                shown = f'<span style="color:{GRIS};">N/A</span>'
            parts.append(f'<b>{self._e(label)}:</b> {shown}')
        logo = '<img src="logo" width="60" height="60">' if 'logo' in self._images else ''
        return (f'<table width="100%" cellspacing="0" cellpadding="0"><tr><td valign="top">'
                f'<div style="font-size:19pt; font-weight:700; color:{TITULO};">CorePulse · {self._e(self.title)}</div>'
                f'<div style="font-size:10pt; font-weight:600; color:{AZUL};">{self._e(self.subtitle)}</div></td>'
                f'<td width="70" align="right" valign="top">{logo}</td></tr></table>'
                f'<p style="margin-top:8px; font-size:8.5pt;">' + ' &nbsp;|&nbsp; '.join(parts) + '</p>'
                f'<hr style="color:{LINEA};">')

    def finish(self):
        if self._finished:
            return
        self._finished = True
        logo = _logo_image()
        if logo is not None:
            self._images['logo'] = logo
        body = ''.join(self._parts)
        closing = ('' if ('N/A significa' in body or 'N/A indica' in body) else
                   f'<p style="color:{GRIS}; font-size:7.5pt; margin-top:10px;">N/A indica un dato que Windows o el hardware '
                   f'no informaron; CorePulse no lo estima.</p>')
        html = (f'<html><body style="font-family:\'Segoe UI\'; font-size:9pt; color:{TINTA};">'
                + self._header_html() + body + closing + '</body></html>')
        doc = QTextDocument()
        doc.setDefaultFont(QFont('Segoe UI', 9))
        for name, image in self._images.items():
            doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl(name), image)
        doc.setHtml(html)
        writer = QPdfWriter(str(self.path))
        writer.setTitle('CorePulse · ' + self.title)
        writer.setCreator('CorePulse')
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.Letter))
        writer.setPageMargins(QMarginsF(16, 14, 16, 16), QPageLayout.Unit.Millimeter)
        writer.setResolution(96)
        area = writer.pageLayout().paintRectPixels(writer.resolution())
        footer = 26
        body_h = area.height() - footer
        doc.setPageSize(QSizeF(area.width(), body_h))
        _keep_headings_with_content(doc, body_h, keep=95)
        if closing:
            _drop_lonely_closing(doc, body_h)
        pages = max(1, doc.pageCount())
        try:
            from core.runtime import VERSION
        except Exception:
            VERSION = ''
        painter = QPainter(writer)
        if not painter.isActive():
            raise OSError('Qt no pudo iniciar el escritor PDF')
        try:
            for index in range(pages):
                if index and not writer.newPage():
                    raise OSError('Qt no pudo crear una página nueva')
                painter.save()
                painter.translate(0, -index * body_h)
                context = QAbstractTextDocumentLayout.PaintContext()
                context.clip = QRectF(0, index * body_h, area.width(), body_h)
                painter.setClipRect(context.clip)
                doc.documentLayout().draw(painter, context)
                painter.restore()
                painter.setPen(QColor(LINEA))
                painter.drawLine(0, area.height() - 18, int(area.width()), area.height() - 18)
                painter.setPen(QColor(GRIS))
                painter.setFont(QFont('Segoe UI', 7))
                version = f'CorePulse {VERSION} · ' if VERSION else 'CorePulse · '
                painter.drawText(QRectF(0, area.height() - 15, area.width(), 14), Qt.AlignmentFlag.AlignLeft,
                                 f'{version}Informe {self.number} · Generado localmente el {self.generated}')
                painter.drawText(QRectF(0, area.height() - 15, area.width(), 14), Qt.AlignmentFlag.AlignRight,
                                 f'Página {index + 1} de {pages}')
        finally:
            painter.end()
        self.page = pages


def _keep_headings_with_content(doc, page_height, keep=95):
    """Qt no tiene «keep-with-next»: si un título queda a menos de `keep` px del pie,
    se fuerza un salto de página antes del título para que no quede solo."""
    layout = doc.documentLayout()
    block = doc.begin()
    while block.isValid():
        if block.blockFormat().headingLevel() and not block.blockFormat().pageBreakPolicy():
            rect = layout.blockBoundingRect(block)
            offset = rect.top() % page_height
            # Títulos seguidos (sección + título de gráfico) viajan juntos con lo que sigue.
            need = rect.height()
            following = block.next()
            while following.isValid() and following.blockFormat().headingLevel():
                need += layout.blockBoundingRect(following).height()
                following = following.next()
            if following.isValid() and QTextCursor(following).currentTable() is None and following.next().isValid()                     and QTextCursor(following.next()).currentTable() is not None:
                # Una línea de introducción entre el título y la tabla también viaja con ellos.
                need += layout.blockBoundingRect(following).height()
                following = following.next()
            if following.isValid():
                table = QTextCursor(following).currentTable()
                height = (layout.frameBoundingRect(table).height() if table is not None
                          else layout.blockBoundingRect(following).height())
                # Gráficos completos; de las tablas, al menos cabecera y primeras filas.
                need += max(keep, min(height, 340 if table is None else 260))
            if offset > 0 and page_height - offset < need:
                fmt = block.blockFormat()
                fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
                QTextCursor(block).setBlockFormat(fmt)
        block = block.next()


def _drop_lonely_closing(doc, page_height):
    """Quita la nota N/A del final si por sí sola abriría una página nueva."""
    layout = doc.documentLayout()
    last = doc.lastBlock()
    while last.isValid() and not last.text().strip():
        last = last.previous()
    previous = last.previous()
    if not last.isValid() or not previous.isValid():
        return
    if int(layout.blockBoundingRect(last).top() // page_height) > int(layout.blockBoundingRect(previous).bottom() // page_height):
        cursor = QTextCursor(last)
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        cursor.removeSelectedText()


# ---------------------------------------------------------------- reglas de recomendaciones
# Pasos que derivan primero a los módulos de CorePulse. Los insumos son orientativos y
# solo se muestran cuando aplican al tipo de problema; ningún paso modifica Windows solo.
RECOMMENDATIONS = {
    'cpu': ('Procesador (CPU)', 'Mejorar la refrigeración', [
        'Revisa la temperatura en CPU dentro de CorePulse con el equipo en reposo y en carga.',
        'Comprueba que las entradas y salidas de aire no tengan polvo ni estén tapadas.',
        'Limpia disipador y ventiladores con aire comprimido.',
        'Repite el Benchmark de CPU en CorePulse para comparar la temperatura.'],
        ['Aire comprimido', 'Pasta térmica (solo si la temperatura sigue alta en carga)'], 'temperatura alta solución'),
    'gpu': ('Tarjeta gráfica (GPU)', 'Revisar temperatura y carga gráfica', [
        'Revisa la GPU en CorePulse cerrando juegos y programas exigentes.',
        'Limpia los ventiladores de la tarjeta gráfica y revisa el flujo de aire del gabinete.',
        'Repite el Benchmark de GPU en CorePulse y compara temperatura y FPS.'],
        ['Aire comprimido'], 'temperatura alta solución'),
    'ram': ('Memoria RAM', 'Gestionar procesos en segundo plano', [
        'Abre RAM y Tendencias en CorePulse para ver si el uso alto se repite.',
        'Cierra las aplicaciones que no estés usando.',
        'Revisa los programas que se abren al iniciar Windows.',
        'Usa la limpieza de RAM de CorePulse solo si el uso sigue alto.'],
        [], 'uso alto de memoria RAM solución'),
    'disks': ('Disco', 'Respaldar y revisar el estado del disco', [
        'Guarda una copia de tus archivos importantes.',
        'Abre Almacenamiento en CorePulse y revisa la salud SMART del disco indicado.',
        'Si el estado no es correcto, planifica el reemplazo del disco.'],
        ['Disco externo o almacenamiento en la nube'], 'disco SMART advertencia qué hacer'),
    'smart_disk': ('Disco (SMART)', 'Respaldar y revisar el estado del disco', [
        'Guarda una copia de tus archivos importantes.',
        'Abre Almacenamiento en CorePulse y revisa la salud SMART y el desgaste.',
        'Si el estado no es correcto, planifica el reemplazo del disco.'],
        ['Disco externo o almacenamiento en la nube'], 'disco SMART advertencia qué hacer'),
    'space': ('Almacenamiento', 'Liberar espacio de almacenamiento', [
        'Abre Limpieza de sistema en CorePulse y pulsa Analizar.',
        'Revisa archivos temporales, caché de Windows y Papelera antes de eliminar.',
        'Mueve archivos grandes o poco usados a un disco externo o a la nube.',
        'Desinstala programas que ya no uses.'],
        ['Disco externo o almacenamiento en la nube (opcional)'], 'liberar espacio disco Windows'),
    'battery': ('Batería', 'Evaluar la capacidad de la batería', [
        'Abre Batería en CorePulse y compara la capacidad actual con la original.',
        'Comprueba si la autonomía todavía cubre tu uso diario.',
        'Si la autonomía no alcanza, valora reemplazar la batería en un servicio técnico.'],
        [], 'batería desgastada notebook qué hacer'),
    'drivers': ('Windows y controladores', 'Revisar dispositivos con error', [
        'Abre Centro de salud en CorePulse y revisa el dispositivo indicado.',
        'Descarga el controlador desde el sitio del fabricante del equipo o del componente.',
        'Reinicia el equipo y vuelve a ejecutar el diagnóstico.'],
        [], 'error controlador dispositivo Windows solución'),
    'driver_device': ('Dispositivo', 'Revisar el controlador del dispositivo', [
        'Identifica el dispositivo indicado en el diagnóstico.',
        'Descarga el controlador desde el sitio del fabricante.',
        'Reinicia y vuelve a ejecutar el diagnóstico en CorePulse.'],
        [], 'error controlador solución'),
    'recovery': ('Recuperación de Windows', 'Comprobar las herramientas de recuperación', [
        'Abre Recuperación en CorePulse y revisa el estado de Windows RE y los puntos de restauración.',
        'Crea un punto de restauración antes de hacer cambios importantes.',
        'Conserva también una copia de tus archivos: la recuperación no es un respaldo.'],
        ['Disco externo para respaldo (recomendado)'], 'activar entorno de recuperación Windows'),
    'bench_cpu': ('Rendimiento de CPU', 'Confirmar el rendimiento del procesador', [
        'Repite el Benchmark de CPU en CorePulse con el equipo enchufado y en reposo.',
        'Revisa la temperatura del procesador durante la prueba.',
        'Compara con resultados anteriores del mismo equipo.'], [], 'rendimiento bajo procesador solución'),
    'bench_gpu': ('Rendimiento de GPU', 'Confirmar el rendimiento gráfico', [
        'Repite el Benchmark de GPU en CorePulse con el equipo enchufado.',
        'Actualiza el controlador gráfico desde el sitio del fabricante.',
        'Revisa la temperatura de la GPU durante la prueba.'], [], 'FPS bajos tarjeta gráfica solución'),
    'bench_ram': ('Rendimiento de RAM', 'Revisar la memoria', [
        'Repite la prueba de memoria en el Benchmark de CorePulse.',
        'Cierra aplicaciones en segundo plano y compara de nuevo.'], [], 'memoria RAM lenta solución'),
    'bench_ssd': ('Rendimiento del disco', 'Revisar el disco', [
        'Repite la prueba de disco en el Benchmark de CorePulse.',
        'Revisa el espacio libre y la salud SMART en Almacenamiento.'], [], 'disco lento Windows solución'),
    'audio_output': ('Audio', 'Revisar la salida de sonido', [
        'Abre Audio en CorePulse y repite la prueba de canal izquierdo y derecho.',
        'Comprueba el dispositivo de salida predeterminado de Windows.',
        'Prueba con otros audífonos o parlantes.'], [], 'sonido no funciona Windows solución'),
    'microphone': ('Micrófono', 'Revisar el micrófono', [
        'Abre Audio en CorePulse y repite la prueba de micrófono.',
        'Revisa los permisos de micrófono en la configuración de privacidad de Windows.'], [], 'micrófono no funciona Windows'),
    'trends': ('Tendencias', 'Revisar si el problema se repite', [
        'Abre Tendencias en CorePulse y compara las sesiones de Windows.',
        'Identifica si la temperatura o el uso alto aparecen siempre en las mismas condiciones.'], [], 'monitorear temperatura PC'),
}

TIPS = {
    'space': 'Mantener al menos un 20 % de espacio libre en un SSD ayuda a conservar su rendimiento y su vida útil, especialmente durante escrituras intensas.',
    'cpu': 'Una limpieza del disipador cada seis meses y un buen flujo de aire bajan varios grados la temperatura del procesador.',
    'gpu': 'La temperatura de la tarjeta gráfica depende tanto de sus ventiladores como del flujo de aire del gabinete.',
    'ram': 'Muchos programas que se abren al iniciar Windows ocupan memoria aunque no los uses; revisarlos libera RAM sin cambiar hardware.',
    'disks': 'Un disco con advertencias SMART puede fallar sin aviso: la copia de seguridad es lo primero.',
    'smart_disk': 'Un disco con advertencias SMART puede fallar sin aviso: la copia de seguridad es lo primero.',
    'battery': 'Evitar mantener la batería al 100 % y a alta temperatura durante horas ayuda a conservar su capacidad.',
    'recovery': 'Un punto de restauración antes de cambios importantes permite volver atrás sin perder tus archivos.',
    'default': 'Ejecutar el diagnóstico de CorePulse de forma periódica permite detectar cambios antes de que se conviertan en fallas.',
}


def recommendation_items(checks, models=None):
    """Recomendaciones desde reglas locales para los indicadores que requieren atención."""
    models = models or {}
    items = []
    pending = [row for row in checks or [] if isinstance(row, dict) and row.get('state') in ('attention', 'critical')]
    for row in sorted(pending, key=lambda r: r.get('state') != 'critical'):
        key = str(row.get('key') or '')
        base = RECOMMENDATIONS.get(key) or RECOMMENDATIONS.get(key.split('_')[0] if key.startswith('bench_') else '')
        model = str(row.get('model') or models.get(key) or '').strip()
        if base:
            component, action, steps, supplies, query = base
        else:
            component, action = str(row.get('title') or 'Comprobación'), 'Revisar en CorePulse'
            steps = [str(row.get('detail') or 'Revisa este resultado en el módulo correspondiente de CorePulse.')]
            supplies, query = [], str(row.get('title') or '') + ' solución'
        items.append({'component': component + (f' · {model}' if model else ''), 'state': row.get('state'),
                      'action': action, 'steps': steps, 'supplies': supplies,
                      'tutorial': ' '.join(x for x in (model, query) if x)})
    return items


def professional_tip(checks):
    for row in sorted((r for r in checks or [] if isinstance(r, dict) and r.get('state') in ('critical', 'attention')),
                      key=lambda r: r.get('state') != 'critical'):
        key = str(row.get('key') or '')
        if key in TIPS:
            return TIPS[key], 'Según la comprobación «' + str(row.get('title') or key) + '» de este equipo.'
    return TIPS['default'], ''
