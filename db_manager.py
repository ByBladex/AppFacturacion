import sqlite3
import os
from datetime import datetime
import time
import sys

def get_db_path():
    # Determinar la ruta base
    if getattr(sys, 'frozen', False):
        # Estamos en un ejecutable (PyInstaller)
        base_path = os.path.dirname(sys.executable)
    else:
        # Estamos en un script Python normal
        base_path = os.path.dirname(os.path.abspath(__file__))
        
    return os.path.join(base_path, 'clientes.db')

DB_PATH = get_db_path()

class DBManager:
    def __init__(self):
        self.conn = None
        self.cursor = None
        self._connect()
        self._create_tables()

    def _connect(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.cursor = self.conn.cursor()

    def _create_tables(self):
        # Tabla Clientes
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Clientes (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                nif_cif TEXT UNIQUE NOT NULL,
                direccion TEXT,
                telefono TEXT,
                email TEXT,
                tipo TEXT NOT NULL -- 'Cliente' o 'Proveedor'
            )
        """)
        # Tabla Documentos (Facturas y Albaranes)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS Documentos (
                id INTEGER PRIMARY KEY,
                numero_documento TEXT NOT NULL,
                tipo TEXT NOT NULL, -- 'Compra' o 'Venta'
                documento TEXT NOT NULL, -- 'Factura' o 'Albaran'
                fecha TEXT NOT NULL,
                id_cliente INTEGER NOT NULL,
                subtotal REAL,
                iva_porcentaje REAL,
                total REAL,
                texto_legal TEXT,
                sujeto_pasivo INTEGER,
                metodo_pago TEXT,
                FOREIGN KEY (id_cliente) REFERENCES Clientes(id),
                UNIQUE(numero_documento, documento)
            )
        """)
        # Tabla LineasDocumento
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS LineasDocumento (
                id INTEGER PRIMARY KEY,
                id_documento INTEGER NOT NULL,
                tipo_material TEXT NOT NULL,
                peso_kg REAL,
                descripcion TEXT, -- Ahora opcional
                cantidad REAL,
                unidad TEXT,
                precio_unitario REAL,
                importe REAL,
                FOREIGN KEY (id_documento) REFERENCES Documentos(id)
            )
        """)
        # Tabla ConfiguracionEmpresa
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS ConfiguracionEmpresa (
                id INTEGER PRIMARY KEY CHECK (id = 1), -- Solo una fila
                nombre TEXT NOT NULL,
                nif_cif TEXT NOT NULL,
                direccion TEXT,
                telefono TEXT,
                email TEXT,
                carpeta_documentos TEXT
            )
        """)
        
        # Lógica de migración: Añadir columna carpeta_documentos si no existe
        try:
            self.cursor.execute("SELECT carpeta_documentos FROM ConfiguracionEmpresa LIMIT 1")
        except sqlite3.OperationalError:
            self.cursor.execute("ALTER TABLE ConfiguracionEmpresa ADD COLUMN carpeta_documentos TEXT")
            self.conn.commit()
            
        # Lógica de migración: Añadir columna metodo_pago a Documentos si no existe
        try:
            self.cursor.execute("SELECT metodo_pago FROM Documentos LIMIT 1")
        except sqlite3.OperationalError:
            self.cursor.execute("ALTER TABLE Documentos ADD COLUMN metodo_pago TEXT")
            self.conn.commit()
        # Insertar valores por defecto si no existen
        self.cursor.execute("SELECT COUNT(*) FROM ConfiguracionEmpresa")
        if self.cursor.fetchone()[0] == 0:
            self.cursor.execute("""
                INSERT INTO ConfiguracionEmpresa (id, nombre, nif_cif, direccion, telefono, email, carpeta_documentos)
                VALUES (1, 'COLÓN STEEL S.L.', 'B98765432', 'Calle del Acero, 1, 28005 Madrid', '91 123 45 67', 'contacto@colonsteel.com', '')
            """)
        self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()

    # --- Métodos para Clientes ---

    def add_cliente(self, nombre, nif_cif, direccion, telefono, email, tipo):
        try:
            self.cursor.execute("""
                INSERT INTO Clientes (nombre, nif_cif, direccion, telefono, email, tipo)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre, nif_cif, direccion, telefono, email, tipo))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False # NIF/CIF ya existe

    def get_clientes(self, tipo=None):
        if tipo:
            self.cursor.execute("SELECT * FROM Clientes WHERE tipo=?", (tipo,))
        else:
            self.cursor.execute("SELECT * FROM Clientes")
        return self.cursor.fetchall()

    def get_cliente_by_id(self, cliente_id):
        self.cursor.execute("SELECT * FROM Clientes WHERE id=?", (cliente_id,))
        return self.cursor.fetchone()

    def update_cliente(self, id, nombre, nif_cif, direccion, telefono, email, tipo):
        try:
            self.cursor.execute("""
                UPDATE Clientes SET nombre=?, nif_cif=?, direccion=?, telefono=?, email=?, tipo=?
                WHERE id=?
            """, (nombre, nif_cif, direccion, telefono, email, tipo, id))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False # NIF/CIF ya existe

    def delete_cliente(self, id):
        # Verificar si el cliente tiene documentos asociados antes de eliminar
        self.cursor.execute("SELECT COUNT(*) FROM Documentos WHERE id_cliente=?", (id,))
        if self.cursor.fetchone()[0] > 0:
            return False # No se puede eliminar si tiene documentos asociados
        
        self.cursor.execute("DELETE FROM Clientes WHERE id=?", (id,))
        self.conn.commit()
        return True

    # --- Métodos para Documentos (Facturas y Albaranes) ---

    def add_documento(self, numero_documento, tipo, documento, fecha, id_cliente, subtotal, iva_porcentaje, sujeto_pasivo, total, texto_legal, metodo_pago, lineas):
        try:
            self.cursor.execute("""
            INSERT INTO Documentos (numero_documento, tipo, documento, fecha, id_cliente, subtotal, iva_porcentaje, sujeto_pasivo, total, texto_legal, metodo_pago)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (numero_documento, tipo, documento, fecha, id_cliente, subtotal, iva_porcentaje, sujeto_pasivo, total, texto_legal, metodo_pago))
            documento_id = self.cursor.lastrowid

            for linea in lineas:
                self.cursor.execute("""
                    INSERT INTO LineasDocumento (id_documento, tipo_material, peso_kg, descripcion, cantidad, unidad, precio_unitario, importe)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (documento_id, linea['tipo_material'], linea['peso_kg'], linea['descripcion'], linea['cantidad'], linea['unidad'], linea['precio_unitario'], linea['importe']))

            self.conn.commit()
            return documento_id
        except sqlite3.IntegrityError:
            return None # Número de documento ya existe

    def get_documentos(self, tipo=None, documento=None):
        if tipo and documento:
            self.cursor.execute("SELECT * FROM Documentos WHERE tipo=? AND documento=? ORDER BY fecha DESC", (tipo, documento))
        elif tipo:
            self.cursor.execute("SELECT * FROM Documentos WHERE tipo=? ORDER BY fecha DESC", (tipo,))
        elif documento:
            self.cursor.execute("SELECT * FROM Documentos WHERE documento=? ORDER BY fecha DESC", (documento,))
        else:
            self.cursor.execute("SELECT * FROM Documentos ORDER BY fecha DESC")
        return self.cursor.fetchall()

    def get_documento_details(self, documento_id):
        self.cursor.execute("SELECT * FROM Documentos WHERE id=?", (documento_id,))
        documento = self.cursor.fetchone()
        if not documento:
            return None

        self.cursor.execute("SELECT * FROM LineasDocumento WHERE id_documento=?", (documento_id,))
        lineas = self.cursor.fetchall()

        cliente = self.get_cliente_by_id(documento[5]) # id_cliente está en el índice 5

        # Convertir a diccionario para mejor manejo
        # Orden de columnas: id, numero_documento, tipo, documento, fecha, id_cliente, subtotal, iva_porcentaje, total, texto_legal, sujeto_pasivo, metodo_pago
        documento_dict = {
            'id': documento[0],
            'numero_documento': documento[1],
            'tipo': documento[2],
            'documento': documento[3],
            'fecha': documento[4],
            'id_cliente': documento[5],
            'subtotal': documento[6],
            'iva_porcentaje': documento[7],
            'total': documento[8],
            'texto_legal': documento[9],
            'sujeto_pasivo': documento[10],
            'metodo_pago': documento[11] if len(documento) > 11 else 'No especificado',
            'cliente': {
                'id': cliente[0],
                'nombre': cliente[1],
                'nif_cif': cliente[2],
                'direccion': cliente[3],
                'telefono': cliente[4],
                'email': cliente[5],
                'tipo': cliente[6]
            },
            'lineas': [{
                'id': l[0],
                'tipo_material': l[2],
                'peso_kg': l[3],
                'descripcion': l[4],
                'cantidad': l[5],
                'unidad': l[6],
                'precio_unitario': l[7],
                'importe': l[8]
            } for l in lineas]
        }
        return documento_dict

    def get_next_documento_number(self, tipo, documento):
        prefix = 'V' if tipo == 'Venta' else 'C'
        doc_prefix = 'F' if documento == 'Factura' else 'A'
        fecha = datetime.now().strftime("%Y%m%d")
        timestamp = int(time.time() * 1000)

        # Buscar el último número de documento para el tipo, documento y año
        self.cursor.execute(f"""
            SELECT numero_documento FROM Documentos
            WHERE tipo=? AND documento=? AND numero_documento LIKE '{doc_prefix}{prefix}-%-%'
            ORDER BY numero_documento DESC
            LIMIT 1
        """, (tipo, documento))
        
        last_num = self.cursor.fetchone()
        
        if last_num:
            try:
                # Ejemplo: FV-2025-001 -> 001
                # Asegurar que last_num[0] sea string
                last_num_str = str(last_num[0])
                last_seq = int(last_num_str.split('-')[-1])
                next_seq = last_seq + 1
            except (ValueError, AttributeError):
                next_seq = 1
        else:
            next_seq = 1
            
        return f"{doc_prefix}{prefix}-{fecha}-{timestamp}"
    
    # --- Métodos para Configuración de Empresa ---
    
    def get_configuracion_empresa(self):
        self.cursor.execute("SELECT * FROM ConfiguracionEmpresa WHERE id=1")
        return self.cursor.fetchone()
    
    def update_configuracion_empresa(self, nombre, nif_cif, direccion, telefono, email, carpeta_documentos=None):
        if carpeta_documentos is not None:
            self.cursor.execute("""
                UPDATE ConfiguracionEmpresa SET nombre=?, nif_cif=?, direccion=?, telefono=?, email=?, carpeta_documentos=?
                WHERE id=1
            """, (nombre, nif_cif, direccion, telefono, email, carpeta_documentos))
        else:
            self.cursor.execute("""
                UPDATE ConfiguracionEmpresa SET nombre=?, nif_cif=?, direccion=?, telefono=?, email=?
                WHERE id=1
            """, (nombre, nif_cif, direccion, telefono, email))
        self.conn.commit()
        return True

if __name__ == '__main__':
    # Ejemplo de uso y prueba de la base de datos
    # NOTA: Para probar, se debe borrar el archivo clientes.db
    
    db = DBManager()
    print("Base de datos inicializada.")

    # Añadir un cliente/proveedor
    db.add_cliente("Chatarrería Metales S.L.", "B12345678", "Calle Falsa 123", "910000000", "metales@ejemplo.com", "Proveedor")
    db.add_cliente("Cliente Particular A", "12345678A", "Av. Principal 45", "600000000", "particular@ejemplo.com", "Cliente")

    clientes = db.get_clientes()
    print("\nClientes:")
    for c in clientes:
        print(c)

    # Crear un Albarán de Venta
    lineas_venta = [
        {'tipo_material': 'Cobre', 'peso_kg': 100.5, 'descripcion': 'Cobre limpio', 'cantidad': 100.5, 'unidad': 'kg', 'precio_unitario': 5.50, 'importe': 100.5 * 5.50},
        {'tipo_material': 'Aluminio', 'peso_kg': 500.0, 'descripcion': 'Aluminio perfil', 'cantidad': 500.0, 'unidad': 'kg', 'precio_unitario': 1.20, 'importe': 500.0 * 1.20}
    ]
    subtotal_venta = sum(l['importe'] for l in lineas_venta)
    iva_porcentaje = 21.0
    total_venta = subtotal_venta * (1 + iva_porcentaje / 100)
    
    num_albaran_venta = db.get_next_documento_number('Venta', 'Albaran')
    db.add_documento(
        numero_documento=num_albaran_venta,
        tipo='Venta',
        documento='Albaran',
        fecha=datetime.now().strftime('%Y-%m-%d'),
        id_cliente=clientes[1][0], # Cliente Particular A
        subtotal=subtotal_venta,
        iva_porcentaje=iva_porcentaje,
        total=total_venta,
        texto_legal="Albarán sin valor de factura.",
        lineas=lineas_venta
    )

    documentos = db.get_documentos(documento='Albaran')
    print("\nAlbaranes:")
    for d in documentos:
        print(d)

    db.close()
