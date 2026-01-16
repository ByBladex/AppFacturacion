from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
import os
from datetime import datetime
from db_manager import DBManager
import sys

def generate_pdf(documento_data, carpeta_destino=None):
    """
    Genera un PDF de Factura o Albarán a partir de los datos proporcionados.
    documento_data debe ser el diccionario devuelto por DBManager.get_documento_details.
    carpeta_destino: Carpeta personalizada donde guardar el PDF. Si es None, usa la configuración de la empresa.
    """
    
    # Obtener configuración de la empresa desde la base de datos
    try:
        db = DBManager()
        empresa_config = db.get_configuracion_empresa()
        db.close()
        
        if empresa_config:
            EMPRESA_INFO = {
                "nombre": empresa_config[1],
                "nif_cif": empresa_config[2],
                "direccion": empresa_config[3],
                "telefono": empresa_config[4],
                "email": empresa_config[5]
            }
        else:
            # Valores por defecto si no hay configuración
            EMPRESA_INFO = {
                "nombre": "COLÓN STEEL S.L.",
                "nif_cif": "B98765432",
                "direccion": "Calle del Acero, 1, 28005 Madrid",
                "telefono": "91 123 45 67",
                "email": "contacto@colonsteel.com"
            }
    except:
        # Valores por defecto en caso de error
        EMPRESA_INFO = {
            "nombre": "COLÓN STEEL S.L.",
            "nif_cif": "B98765432",
            "direccion": "Calle del Acero, 1, 28005 Madrid",
            "telefono": "91 123 45 67",
            "email": "contacto@colonsteel.com"
        }
    
    # Directorio de salida
    if carpeta_destino:
        # Usar carpeta personalizada proporcionada
        output_dir = carpeta_destino
    elif empresa_config and len(empresa_config) > 6 and empresa_config[6]:
        # Usar carpeta configurada en la base de datos
        output_dir = empresa_config[6]
    else:
        # Carpeta por defecto en la ubicación del programa
        if getattr(sys, 'frozen', False):
            # Estamos en un ejecutable (PyInstaller)
            base_path = os.path.dirname(sys.executable)
        else:
            # Estamos en un script Python normal
            base_path = os.path.dirname(os.path.abspath(__file__))
            
        output_dir = os.path.join(base_path, "documentos")
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Nombre del archivo
    doc_type = documento_data['documento']
    filename = f"{documento_data['numero_documento'].replace('/', '-')}_{doc_type}.pdf"
    filepath = os.path.join(output_dir, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4,
                            rightMargin=50, leftMargin=50,
                            topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    
    # Estilos personalizados
    styles.add(ParagraphStyle(name='Header1', fontSize=16, spaceAfter=12, alignment=1))
    styles.add(ParagraphStyle(name='Header2', fontSize=12, spaceAfter=6, alignment=0))
    styles.add(ParagraphStyle(name='NormalSmall', fontSize=9, spaceAfter=4, alignment=0))
    
    story = []

    # --- 1. Cabecera de la Empresa ---
    story.append(Paragraph(EMPRESA_INFO["nombre"], styles['Header1']))
    story.append(Paragraph(f"NIF/CIF: {EMPRESA_INFO['nif_cif']} | Tel: {EMPRESA_INFO['telefono']}", styles['Header2']))
    story.append(Paragraph(EMPRESA_INFO["direccion"], styles['Header2']))
    story.append(Spacer(1, 12))

    # --- 2. Título del Documento ---
    tipo_doc = f"{documento_data['documento'].upper()} DE {documento_data['tipo'].upper()}"
    story.append(Paragraph(f"<b>{tipo_doc}</b>", styles['Header1']))
    story.append(Spacer(1, 12))

    # --- 3. Datos del Documento y del Cliente ---
    cliente = documento_data['cliente']
    
    data_doc = [
        [Paragraph(f"<b>Nº {documento_data['documento']}:</b> {documento_data['numero_documento']}", styles["NormalSmall"]),
         Paragraph(f"<b>Fecha:</b> {documento_data['fecha']}", styles["NormalSmall"])],
        [Paragraph(f"<b>Cliente/Proveedor:</b> {cliente['nombre']}", styles["NormalSmall"]),
         Paragraph(f"<b>NIF/CIF:</b> {cliente['nif_cif']}", styles["NormalSmall"])],
        [Paragraph(f"<b>Dirección:</b> {cliente['direccion']}", styles["NormalSmall"]),
         Paragraph(f"<b>Teléfono:</b> {cliente['telefono']}", styles["NormalSmall"])],
        [Paragraph(f"<b>Método de Pago:</b> {documento_data.get('metodo_pago', 'No especificado')}", styles["NormalSmall"]),
         Paragraph("", styles["NormalSmall"])],
    ]
    
    table_doc_info = Table(data_doc, colWidths=[doc.width/2.0, doc.width/2.0])
    table_doc_info.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(table_doc_info)
    story.append(Spacer(1, 24))

    # --- 4. Tabla de Líneas del Documento ---
    
    # Cabecera de la tabla
    data_lineas = [
        ["Tipo Material", "Descripción", "Peso (kg)", "Cantidad", "Unidad", "P. Unitario", "Importe"]
    ]
    
    # Filas de la tabla
    for linea in documento_data['lineas']:
        # Mostrar importe y precio solo si es Factura
        precio_unitario_str = f"{linea['precio_unitario']:.2f} €" if doc_type == 'Factura' else '-'
        importe_str = f"{linea['importe']:.2f} €" if doc_type == 'Factura' else '-'

        data_lineas.append([
            linea['tipo_material'],
            linea['descripcion'] if linea['descripcion'] else '-',
            f"{linea['peso_kg']:.2f}",
            f"{linea['cantidad']:.2f}",
            linea['unidad'],
            precio_unitario_str,
            importe_str
        ])

    # Definición de la tabla
    table_lineas = Table(data_lineas, colWidths=[doc.width*0.15, doc.width*0.25, doc.width*0.1, doc.width*0.1, doc.width*0.1, doc.width*0.15, doc.width*0.15])
    
    # Estilo de la tabla
    table_lineas.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 0), (1, -1), 'LEFT'), # Tipo Material y Descripción a la izquierda
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
    ]))
    story.append(table_lineas)
    story.append(Spacer(1, 24))

    # --- 5. Totales y Resumen (Solo si es Factura) ---
    if doc_type == 'Factura':
        # Convertir valores a float para evitar errores de tipo
        try:
            subtotal = float(documento_data['subtotal']) if documento_data['subtotal'] is not None else 0.0
            total = float(documento_data['total']) if documento_data['total'] is not None else 0.0
            iva_porcentaje = float(documento_data['iva_porcentaje']) if documento_data['iva_porcentaje'] is not None else 0.0
        except (ValueError, TypeError):
            subtotal = 0.0
            total = 0.0
            iva_porcentaje = 0.0
        
        # Datos de totales
        data_totales = [
            ["Subtotal:", f"{subtotal:.2f} €"],
            [f"IVA ({iva_porcentaje:.2f}%):", f"{(total - subtotal):.2f} €"],
            ["TOTAL:", f"{total:.2f} €"]
        ]
        
        # Tabla de totales (alineada a la derecha)
        table_totales = Table(data_totales, colWidths=[doc.width*0.2, doc.width*0.2])
        table_totales.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('BACKGROUND', (0, 2), (-1, 2), colors.lightgrey),
        ]))
        
        # Usar una tabla invisible para alinear la tabla de totales a la derecha
        spacer_table = Table([['', table_totales]], colWidths=[doc.width*0.6, doc.width*0.4])
        spacer_table.setStyle(TableStyle([
            ('LEFTPADDING', (0,0), (0,0), 0),
            ('RIGHTPADDING', (0,0), (0,0), 0),
            ('BOTTOMPADDING', (0,0), (0,0), 0),
            ('TOPPADDING', (0,0), (0,0), 0),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        story.append(spacer_table)
        story.append(Spacer(1, 24))

    # --- 6. Texto Legal ---
        # Texto legal del IVA Sujeto Pasivo (Art. 84.Uno.2º LIVA)
    if documento_data.get('sujeto_pasivo') and documento_data['documento'] == 'Factura':
        story.append(Paragraph("<b>Inversión del Sujeto Pasivo:</b>", styles['Normal']))
        story.append(Paragraph("Operación de inversión del sujeto pasivo conforme al artículo 84.Uno.2º.e) de la Ley 37/1992 del Impuesto sobre el Valor Añadido (LIVA).", styles['NormalSmall']))
        story.append(Spacer(1, 12))

    # Texto legal fijo
    texto_legal_fijo = "Declaro que los productos detallados en el presente documento son de mi propiedad, de procedencia lícita y se encuentran libres de toda carga y gravamen. Asimismo, manifiesto mi conformidad con el precio fijado para los mencionados productos."
    story.append(Paragraph("<b>Condiciones Legales:</b>", styles["Normal"]))
    story.append(Paragraph(texto_legal_fijo, styles["NormalSmall"]))
    story.append(Spacer(1, 12))

    # Texto legal adicional (opcional)
    if documento_data.get("texto_legal") and documento_data["texto_legal"].strip():
        story.append(Paragraph("<b>Notas Adicionales:</b>", styles["Normal"]))
        story.append(Paragraph(str(documento_data["texto_legal"]), styles["NormalSmall"]))
        story.append(Spacer(1, 12))

    # --- 7. Firma (Solo para Compra, si aplica) ---
    if documento_data['tipo'] == 'Compra':
        story.append(Paragraph("Recibí conforme:", styles['Normal']))
        story.append(Spacer(1, 30))
        story.append(Paragraph("_____________________________", styles['Normal']))
        story.append(Paragraph(f"Firma del {cliente['tipo']}", styles['NormalSmall']))

    # Construir el PDF
    doc.build(story)
    
    return filepath

if __name__ == '__main__':
    # Ejemplo de uso con datos simulados (similar a la salida de db_manager)
    
    # Simular datos de un Albarán de Venta
    albaran_venta_data = {
        'id': 1,
        'numero_documento': 'AV-2025-001',
        'tipo': 'Venta',
        'documento': 'Albaran',
        'fecha': '2025-11-04',
        'id_cliente': 2,
        'subtotal': 1272.75,
        'iva_porcentaje': 21.0,
        'total': 1540.83,
        'texto_legal': 'Documento sin valor de factura. Pendiente de facturación.',
        'cliente': {
            'id': 2,
            'nombre': 'Cliente Particular A',
            'nif_cif': '12345678A',
            'direccion': 'Av. Principal 45, 28002 Madrid',
            'telefono': '600000000',
            'email': 'particular@ejemplo.com',
            'tipo': 'Cliente'
        },
        'lineas': [
            {'id': 1, 'tipo_material': 'Cobre', 'peso_kg': 100.5, 'descripcion': 'Cobre limpio', 'cantidad': 100.5, 'unidad': 'kg', 'precio_unitario': 5.50, 'importe': 552.75},
            {'id': 2, 'tipo_material': 'Aluminio', 'peso_kg': 500.0, 'descripcion': 'Aluminio perfil', 'cantidad': 500.0, 'unidad': 'kg', 'precio_unitario': 1.20, 'importe': 600.00},
            {'id': 3, 'tipo_material': 'Latón', 'peso_kg': 150.0, 'descripcion': None, 'cantidad': 150.0, 'unidad': 'kg', 'precio_unitario': 0.80, 'importe': 120.00}
        ]
    }
    
    print("Generando PDF de Albarán de Venta...")
    path_albaran = generate_pdf(albaran_venta_data)
    print(f"PDF de Albarán generado en: {path_albaran}")
    
    # Simular datos de una Factura de Compra
    factura_compra_data = {
        'id': 2,
        'numero_documento': 'FC-2025-001',
        'tipo': 'Compra',
        'documento': 'Factura',
        'fecha': '2025-11-04',
        'id_cliente': 1,
        'subtotal': 800.00,
        'iva_porcentaje': 0.0, # Las compras a particulares pueden no llevar IVA
        'total': 800.00,
        'texto_legal': 'Pago realizado en efectivo según normativa vigente. Se adjunta copia del DNI del proveedor.',
        'cliente': {
            'id': 1,
            'nombre': 'Proveedor Minorista B',
            'nif_cif': 'Y9876543B',
            'direccion': 'Calle del Metal 10, 28003 Madrid',
            'telefono': '611111111',
            'email': 'proveedor@ejemplo.com',
            'tipo': 'Proveedor'
        },
        'lineas': [
            {'id': 4, 'tipo_material': 'Hierro', 'peso_kg': 2500.0, 'descripcion': 'Hierro chatarra', 'cantidad': 2500.0, 'unidad': 'kg', 'precio_unitario': 0.20, 'importe': 500.00},
            {'id': 5, 'tipo_material': 'Plomo', 'peso_kg': 100.0, 'descripcion': 'Baterías plomo', 'cantidad': 100.0, 'unidad': 'kg', 'precio_unitario': 3.00, 'importe': 300.00}
        ]
    }

    print("Generando PDF de Factura de Compra...")
    path_compra = generate_pdf(factura_compra_data)
    print(f"PDF de Factura generado en: {path_compra}")
    
    # Verificar que se creó el directorio 'documentos'
    output_dir = os.path.join(os.path.dirname(__file__), "documentos")
    print(f"Directorio 'documentos' existe: {os.path.isdir(output_dir)}")
