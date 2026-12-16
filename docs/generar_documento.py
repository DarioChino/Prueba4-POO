"""Formatea el documento creado con el MCP de Office y lo exporta a PDF.

El MCP de Office crea el .docx con títulos y párrafos. Este script de apoyo
completa lo que el MCP no expone: hoja carta, tipografía, viñetas reales de
Word, imágenes PNG centradas, bloques de código, encabezado en todas las
páginas y numeración inferior. Luego exporta el PDF con Microsoft Word por
COM (pywin32).
"""

from pathlib import Path
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

BASE = Path(__file__).resolve().parent
DOCX = BASE / 'Documentacion_Viajes_Aventura.docx'
PDF = BASE / 'Documentacion_Viajes_Aventura.pdf'
DIAGRAMAS = BASE / 'diagramas'

NOMBRE = 'Darío Candia Jiménez'
CURSO = 'TI3021 Programación Orientada a Objetos Seguro - Evaluación 4'
TITULO_DOCUMENTO = 'Documentación del Sistema Viajes Aventura'

CLAVES_IMAGENES = (
    'casos_uso',
    'bpmn_01_reservar_paquete',
    'bpmn_02_cancelar_reserva',
    'bpmn_03a_registro',
    'bpmn_03b_inicio_sesion',
    'bpmn_04_gestion_paquetes',
    'uml_clases_modelos',
    'uml_clases_servicios',
    'arquitectura',
)

ANCHO_PAGINA_CM = 21.59
ALTO_PAGINA_CM = 27.94
MARGEN_CM = 2.5
ANCHO_UTIL_CM = ANCHO_PAGINA_CM - 2 * MARGEN_CM
ALTO_MAX_IMAGEN_CM = ALTO_PAGINA_CM - 2 * MARGEN_CM - 1.9

GRIS = RGBColor(0x59, 0x59, 0x59)
AZUL_OSCURO = RGBColor(0x1F, 0x3B, 0x63)

_SUCESORES_PBDR = (
    'w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:kinsoku', 'w:wordWrap',
    'w:overflowPunct', 'w:topLinePunct', 'w:autoSpaceDE', 'w:autoSpaceDN',
    'w:bidi', 'w:adjustRightInd', 'w:snapToGrid', 'w:spacing', 'w:ind',
    'w:contextualSpacing', 'w:mirrorIndents', 'w:suppressOverlap', 'w:jc',
    'w:textDirection', 'w:textAlignment', 'w:textboxTightWrap',
    'w:outlineLvl', 'w:divId', 'w:cnfStyle', 'w:rPr', 'w:sectPr',
    'w:pPrChange',
)
_SUCESORES_SHD = _SUCESORES_PBDR[1:]


def _limpiar_parrafo(parrafo) -> None:
    """Elimina los runs existentes para reemplazar el contenido del párrafo."""
    for run in list(parrafo.runs):
        run._element.getparent().remove(run._element)


def _borde_inferior(parrafo, color: str = 'BFBFBF') -> None:
    """Agrega una línea inferior fina al párrafo (usada en el encabezado)."""
    propiedades = parrafo._p.get_or_add_pPr()
    existente = propiedades.find(qn('w:pBdr'))
    if existente is not None:
        propiedades.remove(existente)
    bordes = OxmlElement('w:pBdr')
    inferior = OxmlElement('w:bottom')
    inferior.set(qn('w:val'), 'single')
    inferior.set(qn('w:sz'), '4')
    inferior.set(qn('w:space'), '4')
    inferior.set(qn('w:color'), color)
    bordes.append(inferior)
    propiedades.insert_element_before(bordes, *_SUCESORES_PBDR)


def _sombreado_parrafo(parrafo, relleno: str) -> None:
    """Aplica un fondo gris claro al párrafo (usado en los bloques de código)."""
    propiedades = parrafo._p.get_or_add_pPr()
    sombreado = OxmlElement('w:shd')
    sombreado.set(qn('w:val'), 'clear')
    sombreado.set(qn('w:color'), 'auto')
    sombreado.set(qn('w:fill'), relleno)
    propiedades.insert_element_before(sombreado, *_SUCESORES_SHD)


def _agregar_campo(parrafo, instruccion: str) -> None:
    """Inserta un campo de Word (PAGE o NUMPAGES) con su valor de ejemplo."""
    inicio = OxmlElement('w:fldChar')
    inicio.set(qn('w:fldCharType'), 'begin')
    parrafo.add_run()._r.append(inicio)

    texto_campo = OxmlElement('w:instrText')
    texto_campo.set(qn('xml:space'), 'preserve')
    texto_campo.text = f' {instruccion} '
    parrafo.add_run()._r.append(texto_campo)

    separador = OxmlElement('w:fldChar')
    separador.set(qn('w:fldCharType'), 'separate')
    parrafo.add_run()._r.append(separador)

    parrafo.add_run('1')

    fin = OxmlElement('w:fldChar')
    fin.set(qn('w:fldCharType'), 'end')
    parrafo.add_run()._r.append(fin)


def _fijar_fuente(estilo, nombre: str) -> None:
    """Fija la fuente del estilo sin dejar las fuentes del tema de Word."""
    rpr = estilo.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.insert(0, rfonts)
    for atributo in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        rfonts.attrib.pop(qn(atributo), None)
    for atributo in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rfonts.set(qn(atributo), nombre)


def _fijar_color(estilo, color: RGBColor) -> None:
    """Fija el color del estilo sin dejar el color del tema de Word."""
    estilo.font.color.rgb = color
    color_el = estilo.element.rPr.find(qn('w:color'))
    for atributo in ('w:themeColor', 'w:themeShade', 'w:themeTint'):
        color_el.attrib.pop(qn(atributo), None)


def _configurar_estilos(doc) -> None:
    """Define tipografía, justificación y espaciado de los estilos base."""
    normal = doc.styles['Normal']
    _fijar_fuente(normal, 'Calibri')
    normal.font.size = Pt(11)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    titulo = doc.styles['Title']
    _fijar_fuente(titulo, 'Calibri Light')
    _fijar_color(titulo, AZUL_OSCURO)
    titulo.font.size = Pt(24)
    titulo.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo.paragraph_format.space_before = Pt(0)
    titulo.paragraph_format.space_after = Pt(18)
    titulo.paragraph_format.line_spacing = 1.0
    ppr_titulo = titulo.element.find(qn('w:pPr'))
    if ppr_titulo is not None:
        borde = ppr_titulo.find(qn('w:pBdr'))
        if borde is not None:
            ppr_titulo.remove(borde)

    for nombre, tamano, antes, despues in (
        ('Heading 1', 16, 18, 8),
        ('Heading 2', 13, 12, 6),
    ):
        estilo = doc.styles[nombre]
        _fijar_fuente(estilo, 'Calibri Light')
        _fijar_color(estilo, AZUL_OSCURO)
        estilo.font.size = Pt(tamano)
        estilo.paragraph_format.space_before = Pt(antes)
        estilo.paragraph_format.space_after = Pt(despues)
        estilo.paragraph_format.line_spacing = 1.0
        estilo.paragraph_format.keep_with_next = True
        estilo.paragraph_format.keep_together = True

    vinetas = doc.styles['List Bullet']
    _fijar_fuente(vinetas, 'Calibri')
    vinetas.font.size = Pt(11)
    vinetas.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    vinetas.paragraph_format.space_after = Pt(4)
    vinetas.paragraph_format.line_spacing = 1.15


def _configurar_pagina(doc) -> None:
    """Aplica hoja carta y márgenes de 2,5 cm."""
    seccion = doc.sections[0]
    seccion.page_width = Cm(ANCHO_PAGINA_CM)
    seccion.page_height = Cm(ALTO_PAGINA_CM)
    seccion.left_margin = Cm(MARGEN_CM)
    seccion.right_margin = Cm(MARGEN_CM)
    seccion.top_margin = Cm(MARGEN_CM)
    seccion.bottom_margin = Cm(MARGEN_CM)
    seccion.header_distance = Cm(1.1)
    seccion.footer_distance = Cm(1.1)


def _reiniciar_contenedor(contenedor) -> None:
    """Vacía un encabezado o pie para poder reconstruirlo sin duplicar nada."""
    for parrafo in list(contenedor._element.findall(qn('w:p'))):
        contenedor._element.remove(parrafo)


def _configurar_encabezado_y_pie(doc) -> None:
    """Coloca nombre y curso en todas las páginas y la numeración al pie."""
    seccion = doc.sections[0]

    encabezado = seccion.header
    encabezado.is_linked_to_previous = False
    _reiniciar_contenedor(encabezado)

    parrafo_nombre = encabezado.add_paragraph()
    parrafo_nombre.alignment = WD_ALIGN_PARAGRAPH.LEFT
    parrafo_nombre.paragraph_format.space_after = Pt(0)
    parrafo_nombre.paragraph_format.line_spacing = 1.0
    run_nombre = parrafo_nombre.add_run(NOMBRE)
    run_nombre.bold = True
    run_nombre.font.name = 'Calibri'
    run_nombre.font.size = Pt(9)
    run_nombre.font.color.rgb = GRIS

    parrafo_curso = encabezado.add_paragraph()
    parrafo_curso.alignment = WD_ALIGN_PARAGRAPH.LEFT
    parrafo_curso.paragraph_format.space_after = Pt(0)
    parrafo_curso.paragraph_format.line_spacing = 1.0
    run_curso = parrafo_curso.add_run(CURSO)
    run_curso.font.name = 'Calibri'
    run_curso.font.size = Pt(8.5)
    run_curso.font.color.rgb = GRIS
    _borde_inferior(parrafo_curso)

    pie = seccion.footer
    pie.is_linked_to_previous = False
    _reiniciar_contenedor(pie)
    parrafo_pie = pie.add_paragraph()
    parrafo_pie.alignment = WD_ALIGN_PARAGRAPH.CENTER
    parrafo_pie.paragraph_format.space_after = Pt(0)
    parrafo_pie.paragraph_format.line_spacing = 1.0
    parrafo_pie.add_run('Página ')
    _agregar_campo(parrafo_pie, 'PAGE')
    parrafo_pie.add_run(' de ')
    _agregar_campo(parrafo_pie, 'NUMPAGES')
    for run in parrafo_pie.runs:
        run.font.name = 'Calibri'
        run.font.size = Pt(9)
        run.font.color.rgb = GRIS


def _dimensiones_imagen(ruta: Path) -> tuple[float, float]:
    """Calcula ancho y alto en cm para que la imagen quepa en la caja útil."""
    with Image.open(ruta) as imagen:
        ancho_px, alto_px = imagen.size
    ancho_cm = ANCHO_UTIL_CM
    alto_cm = ancho_cm * alto_px / ancho_px
    if alto_cm > ALTO_MAX_IMAGEN_CM:
        alto_cm = ALTO_MAX_IMAGEN_CM
        ancho_cm = alto_cm * ancho_px / alto_px
    return ancho_cm, alto_cm


def _formatear_parrafos(doc) -> dict[str, int]:
    """Convierte marcadores, viñetas, código, imágenes y pies de figura."""
    for parrafo in doc.paragraphs:
        texto = parrafo.text

        if texto == '[[NOMBRE]]':
            _limpiar_parrafo(parrafo)
            parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            parrafo.paragraph_format.space_after = Pt(2)
            parrafo.paragraph_format.line_spacing = 1.0
            run = parrafo.add_run(NOMBRE)
            run.bold = True
            run.font.name = 'Calibri'
            run.font.size = Pt(16)
            run.font.color.rgb = AZUL_OSCURO

        elif texto == '[[CURSO]]':
            _limpiar_parrafo(parrafo)
            parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            parrafo.paragraph_format.space_after = Pt(14)
            parrafo.paragraph_format.line_spacing = 1.0
            run = parrafo.add_run(CURSO)
            run.font.name = 'Calibri'
            run.font.size = Pt(11)
            run.font.color.rgb = GRIS

        elif texto.startswith('[[TITULO:') and texto.endswith(']]'):
            _limpiar_parrafo(parrafo)
            parrafo.style = doc.styles['Title']
            parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            parrafo.add_run(texto[len('[[TITULO:'):-2])

        elif texto.startswith('[[IMG:') and texto.endswith(']]'):
            clave = texto[6:-2].strip()
            if clave not in CLAVES_IMAGENES:
                raise ValueError(f'Imagen desconocida en el documento: {clave}')
            ruta_imagen = DIAGRAMAS / f'{clave}.png'
            if not ruta_imagen.exists():
                raise FileNotFoundError(f'Falta la imagen: {ruta_imagen}')
            ancho_cm, alto_cm = _dimensiones_imagen(ruta_imagen)
            _limpiar_parrafo(parrafo)
            parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            parrafo.paragraph_format.line_spacing = 1.0
            parrafo.paragraph_format.space_before = Pt(6)
            parrafo.paragraph_format.space_after = Pt(4)
            parrafo.paragraph_format.keep_with_next = True
            parrafo.add_run().add_picture(
                str(ruta_imagen), width=Cm(ancho_cm), height=Cm(alto_cm)
            )

        elif texto.startswith('[[CODIGO:') and texto.endswith(']]'):
            codigo = texto[len('[[CODIGO:'):-2]
            _limpiar_parrafo(parrafo)
            parrafo.alignment = WD_ALIGN_PARAGRAPH.LEFT
            parrafo.paragraph_format.left_indent = Cm(0.4)
            parrafo.paragraph_format.space_before = Pt(1)
            parrafo.paragraph_format.space_after = Pt(1)
            parrafo.paragraph_format.line_spacing = 1.0
            parrafo.paragraph_format.keep_together = True
            _sombreado_parrafo(parrafo, 'F2F2F2')
            run = parrafo.add_run(codigo)
            run.font.name = 'Consolas'
            run.font.size = Pt(9.5)

        elif texto.startswith('• '):
            _limpiar_parrafo(parrafo)
            parrafo.style = doc.styles['List Bullet']
            parrafo.add_run(texto[2:])

        elif texto.startswith('Figura '):
            parrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
            parrafo.paragraph_format.space_before = Pt(0)
            parrafo.paragraph_format.space_after = Pt(12)
            parrafo.paragraph_format.line_spacing = 1.0
            parrafo.paragraph_format.keep_together = True
            for run in parrafo.runs:
                run.italic = True
                run.font.size = Pt(9)
                run.font.color.rgb = GRIS

    sobrantes = [p.text for p in doc.paragraphs if '[[' in p.text or ']]' in p.text]
    if sobrantes:
        raise ValueError(f'Quedaron marcadores sin procesar: {sobrantes[:3]}')
    conteo = {
        'vinetas': sum(p.style.name == 'List Bullet' for p in doc.paragraphs),
        'imagenes': len(doc.inline_shapes),
        'figuras': sum(p.text.startswith('Figura ') for p in doc.paragraphs),
        'codigo': sum(any(r.font.name == 'Consolas' for r in p.runs) for p in doc.paragraphs),
    }
    if conteo['imagenes'] != conteo['figuras']:
        raise ValueError(
            f"Hay {conteo['imagenes']} imágenes y {conteo['figuras']} pies de figura."
        )
    return conteo


def _verificar_imagenes(doc) -> None:
    """Comprueba que ninguna imagen supere el ancho o alto útil de la página."""
    for forma in doc.inline_shapes:
        if forma.width > Cm(ANCHO_UTIL_CM) or forma.height > Cm(ALTO_MAX_IMAGEN_CM):
            raise ValueError('Una imagen supera el espacio útil de la página.')


def aplicar_formato() -> dict[str, int]:
    """Abre el .docx generado por el MCP y aplica el formato solicitado."""
    if not DOCX.exists():
        raise FileNotFoundError(f'No existe el documento creado por el MCP: {DOCX}')

    doc = Document(str(DOCX))
    if len(doc.tables) != 0:
        raise ValueError('El documento no debe contener tablas.')

    _configurar_estilos(doc)
    _configurar_pagina(doc)
    _configurar_encabezado_y_pie(doc)
    conteo = _formatear_parrafos(doc)
    _verificar_imagenes(doc)

    doc.core_properties.title = TITULO_DOCUMENTO
    doc.core_properties.author = NOMBRE
    doc.core_properties.subject = 'Documentación técnica del sistema Viajes Aventura'

    doc.save(str(DOCX))
    return conteo


def exportar_pdf() -> None:
    """Exporta el .docx a PDF usando Microsoft Word por COM (pywin32)."""
    try:
        import pythoncom
        import win32com.client
    except ImportError as error:
        raise RuntimeError(
            'pywin32 no está instalado; no se puede exportar con Word por COM.'
        ) from error

    if PDF.exists():
        PDF.unlink()

    pythoncom.CoInitialize()
    word = None
    documento = None
    try:
        word = win32com.client.DispatchEx('Word.Application')
        word.Visible = False
        word.DisplayAlerts = 0
        documento = word.Documents.Open(str(DOCX))
        documento.Fields.Update()
        for indice in range(1, documento.Sections.Count + 1):
            seccion = documento.Sections(indice)
            seccion.Headers.Item(1).Range.Fields.Update()
            seccion.Footers.Item(1).Range.Fields.Update()
        documento.Repaginate()
        documento.ExportAsFixedFormat(str(PDF), 17)
    finally:
        if documento is not None:
            documento.Close(False)
        if word is not None:
            word.Quit()
        pythoncom.CoUninitialize()


def main() -> int:
    """Formatea el documento y genera el PDF; devuelve el código de salida."""
    try:
        conteo = aplicar_formato()
        exportar_pdf()
    except Exception as error:
        print(f'Error: {error}', file=sys.stderr)
        return 1

    print(f'Documento formateado: {DOCX}')
    print(f"  Viñetas reales: {conteo['vinetas']}")
    print(f"  Imágenes en el documento: {conteo['imagenes']}")
    print(f"  Pies de figura: {conteo['figuras']}")
    print(f"  Bloques de código: {conteo['codigo']}")
    print(f'PDF exportado con Word COM: {PDF}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
