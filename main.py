import tkinter as tk
from tkinter import ttk, messagebox
from db_manager import DBManager
from pdf_generator import generate_pdf
from datetime import datetime
import traceback

def main():
    try:
        root = tk.Tk()
        app = FacturacionApp(root)
        root.mainloop()
    except Exception as e:
        with open("error_log.txt", "w") as f:
            f.write(f"An error occurred: {e}\n")
            f.write(traceback.format_exc())

class FacturacionApp:
    def __init__(self, master):
        self.master = master
        master.title("Facturación COLÓN STEEL - Chatarrería")
        master.geometry("1000x700")

        self.db = DBManager()
        
        # Configuración de pestañas
        self.notebook = ttk.Notebook(master)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)

        # Pestañas
        self.tab_clientes = ttk.Frame(self.notebook)
        self.tab_facturar = ttk.Frame(self.notebook)
        self.tab_historial = ttk.Frame(self.notebook)
        self.tab_config_empresa = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_clientes, text='Clientes/Proveedores')
        self.notebook.add(self.tab_facturar, text='Crear Documento')
        self.notebook.add(self.tab_historial, text='Historial de Documentos')
        self.notebook.add(self.tab_config_empresa, text='Configuración')

        # Inicializar contenido de pestañas
        self.setup_clientes_tab()
        self.setup_facturar_tab()
        self.setup_historial_tab()
        self.setup_config_empresa_tab()

    # --- Pestaña de Clientes/Proveedores ---
    def setup_clientes_tab(self):
        # Variables de entrada
        self.cliente_vars = {
            "nombre": tk.StringVar(),
            "nif_cif": tk.StringVar(),
            "direccion": tk.StringVar(),
            "telefono": tk.StringVar(),
            "email": tk.StringVar(),
            "tipo": tk.StringVar(value="Cliente") # Valor por defecto
        }

        # Formulario de entrada
        form_frame = ttk.LabelFrame(self.tab_clientes, text="Añadir/Editar Cliente/Proveedor")
        form_frame.pack(padx=10, pady=10, fill='x')

        labels = ["Nombre/Razón Social:", "NIF/CIF:", "Dirección:", "Teléfono:", "Email:", "Tipo:"]
        entries = ["nombre", "nif_cif", "direccion", "telefono", "email"]
        
        for i, label_text in enumerate(labels):
            row = i // 2
            col = (i % 2) * 2
            
            ttk.Label(form_frame, text=label_text).grid(row=row, column=col, padx=5, pady=5, sticky='w')
            
            if label_text == "Tipo:":
                ttk.Radiobutton(form_frame, text="Cliente", variable=self.cliente_vars["tipo"], value="Cliente").grid(row=row, column=col + 1, padx=5, pady=5, sticky='w')
                ttk.Radiobutton(form_frame, text="Proveedor", variable=self.cliente_vars["tipo"], value="Proveedor").grid(row=row, column=col + 1, padx=5, pady=5, sticky='e')
            else:
                entry_name = entries.pop(0)
                ttk.Entry(form_frame, textvariable=self.cliente_vars[entry_name], width=40).grid(row=row, column=col + 1, padx=5, pady=5, sticky='ew')

        self.save_cliente_button = ttk.Button(form_frame, text="Guardar Cliente/Proveedor", command=self.save_cliente)
        self.save_cliente_button.grid(row=3, column=0, columnspan=4, pady=10)

        # Listado de clientes
        list_frame = ttk.LabelFrame(self.tab_clientes, text="Listado de Clientes y Proveedores")
        list_frame.pack(padx=10, pady=10, fill='both', expand=True)

        self.tree_clientes = ttk.Treeview(list_frame, columns=("ID", "Nombre", "NIF/CIF", "Direccion", "Telefono", "Email", "Tipo"), show='headings')
        self.tree_clientes.heading("ID", text="ID")
        self.tree_clientes.heading("Nombre", text="Nombre/Razón Social")
        self.tree_clientes.heading("NIF/CIF", text="NIF/CIF")
        self.tree_clientes.heading("Direccion", text="Dirección")
        self.tree_clientes.heading("Telefono", text="Teléfono")
        self.tree_clientes.heading("Email", text="Email")
        self.tree_clientes.heading("Tipo", text="Tipo")
        self.tree_clientes.column("ID", width=30, anchor='center')
        self.tree_clientes.column("Nombre", width=150)
        self.tree_clientes.column("NIF/CIF", width=80, anchor='center')
        self.tree_clientes.column("Direccion", width=150)
        self.tree_clientes.column("Telefono", width=80)
        self.tree_clientes.column("Email", width=120)
        self.tree_clientes.column("Tipo", width=60, anchor='center')
        self.tree_clientes.pack(expand=True, fill='both')
        self.tree_clientes.bind('<Double-1>', self.edit_cliente_popup) # Doble click para editar
        
        # Botones de acción
        cliente_buttons_frame = ttk.Frame(list_frame)
        cliente_buttons_frame.pack(fill='x', pady=5)
        ttk.Button(cliente_buttons_frame, text="Editar Cliente Seleccionado", command=self.edit_cliente_popup).pack(side='left', padx=5)
        ttk.Button(cliente_buttons_frame, text="Eliminar Cliente Seleccionado", command=self.delete_cliente).pack(side='left', padx=5)
        
        self.load_clientes()

    def save_cliente(self):
        data = {k: v.get() for k, v in self.cliente_vars.items()}
        
        if not data['nombre'] or not data['nif_cif']:
            messagebox.showerror("Error", "Los campos Nombre y NIF/CIF son obligatorios.")
            return

        success = self.db.add_cliente(
            data['nombre'], data['nif_cif'], data['direccion'], 
            data['telefono'], data['email'], data['tipo']
        )
        
        if success:
            messagebox.showinfo("Éxito", f"{data['tipo']} guardado correctamente.")
            for key, var in self.cliente_vars.items():
                if key != "tipo":
                    var.set("")
            self.cliente_vars["tipo"].set("Cliente")
            self.load_clientes()
            self.update_cliente_dropdown() # Actualizar el desplegable de facturación
        else:
            messagebox.showerror("Error", "El NIF/CIF ya existe en la base de datos.")

    def load_clientes(self):
        for i in self.tree_clientes.get_children():
            self.tree_clientes.delete(i)
            
        clientes = self.db.get_clientes()
        for cliente in clientes:
            # cliente: (id, nombre, nif_cif, direccion, telefono, email, tipo)
            self.tree_clientes.insert('', 'end', values=cliente) # Insertar toda la tupla (id, nombre, nif_cif, direccion, telefono, email, tipo)

    def edit_cliente_popup(self, event=None):
        selected_item = self.tree_clientes.focus()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un cliente para editar.")
            return
        
        values = self.tree_clientes.item(selected_item, 'values')
        cliente_id = values[0]
        
        # Crear ventana emergente
        edit_window = tk.Toplevel(self.master)
        edit_window.title(f"Editar Cliente/Proveedor ID: {cliente_id}")
        
        # Variables de entrada para la ventana emergente
        edit_vars = {
            "nombre": tk.StringVar(value=values[1]),
            "nif_cif": tk.StringVar(value=values[2]),
            "direccion": tk.StringVar(value=values[3]),
            "telefono": tk.StringVar(value=values[4]),
            "email": tk.StringVar(value=values[5]),
            "tipo": tk.StringVar(value=values[6])
        }
        
        labels = ["Nombre/Razón Social:", "NIF/CIF:", "Dirección:", "Teléfono:", "Email:", "Tipo:"]
        entries = ["nombre", "nif_cif", "direccion", "telefono", "email"]
        
        def update_cliente_data():
            data = {k: v.get() for k, v in edit_vars.items()}
            
            if not data['nombre'] or not data['nif_cif']:
                messagebox.showerror("Error", "Los campos Nombre y NIF/CIF son obligatorios.")
                return
            
            success = self.db.update_cliente(
                cliente_id, data['nombre'], data['nif_cif'], data['direccion'], 
                data['telefono'], data['email'], data['tipo']
            )
            
            if success:
                messagebox.showinfo("Éxito", f"{data['tipo']} actualizado correctamente.")
                self.load_clientes()
                self.update_cliente_dropdown()
                edit_window.destroy()
            else:
                messagebox.showerror("Error", "El NIF/CIF ya existe en la base de datos.")

        for i, label_text in enumerate(labels):
            row = i
            col = 0
            
            ttk.Label(edit_window, text=label_text).grid(row=row, column=col, padx=5, pady=5, sticky='w')
            
            if label_text == "Tipo:":
                ttk.Radiobutton(edit_window, text="Cliente", variable=edit_vars["tipo"], value="Cliente").grid(row=row, column=col + 1, padx=5, pady=5, sticky='w')
                ttk.Radiobutton(edit_window, text="Proveedor", variable=edit_vars["tipo"], value="Proveedor").grid(row=row, column=col + 2, padx=5, pady=5, sticky='w')
            else:
                entry_name = entries.pop(0)
                ttk.Entry(edit_window, textvariable=edit_vars[entry_name], width=40).grid(row=row, column=col + 1, columnspan=2, padx=5, pady=5, sticky='ew')

        ttk.Button(edit_window, text="Actualizar Cliente/Proveedor", command=update_cliente_data).grid(row=len(labels), column=0, columnspan=3, pady=10)

    def delete_cliente(self):
        selected_item = self.tree_clientes.focus()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un cliente para eliminar.")
            return
        
        values = self.tree_clientes.item(selected_item, 'values')
        cliente_id = values[0]
        cliente_nombre = values[1]
        
        if messagebox.askyesno("Confirmar Eliminación", f"¿Está seguro de que desea eliminar a {cliente_nombre}?"):
            success = self.db.delete_cliente(cliente_id)
            if success:
                messagebox.showinfo("Éxito", f"{cliente_nombre} eliminado correctamente.")
                self.load_clientes()
                self.update_cliente_dropdown()
            else:
                messagebox.showerror("Error", "No se puede eliminar el cliente. Tiene documentos asociados.")

    # --- Pestaña de Crear Documento ---
    def setup_facturar_tab(self):
        # Variables de Documento
        self.documento_vars = {
            "tipo": tk.StringVar(value="Venta"),
            "documento": tk.StringVar(value="Factura"), # Nuevo campo: Factura o Albaran
            "cliente_id": tk.IntVar(value=0),
            "cliente_nombre": tk.StringVar(value=""),
            "iva_porcentaje": tk.DoubleVar(value=21.0),
            "sujeto_pasivo": tk.BooleanVar(value=False),
            "texto_legal": tk.StringVar(value=""),
            "metodo_pago": tk.StringVar(value="Transferencia Bancaria"),
            "fecha_documento": tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        }
        self.lineas_factura = []
        
        # Frame principal
        main_frame = ttk.Frame(self.tab_facturar)
        main_frame.pack(padx=10, pady=10, fill='both', expand=True)

        # Frame superior (Datos del Documento)
        top_frame = ttk.LabelFrame(main_frame, text="Datos del Documento")
        top_frame.pack(padx=5, pady=5, fill='x')

        # Tipo de Documento (Venta/Compra)
        ttk.Label(top_frame, text="Tipo:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        ttk.Radiobutton(top_frame, text="Venta", variable=self.documento_vars["tipo"], value="Venta", command=self.update_cliente_dropdown).grid(row=0, column=1, padx=5, pady=5, sticky='w')
        ttk.Radiobutton(top_frame, text="Compra", variable=self.documento_vars["tipo"], value="Compra", command=self.update_cliente_dropdown).grid(row=0, column=2, padx=5, pady=5, sticky='w')
        
        # Fecha del Documento
        ttk.Label(top_frame, text="Fecha:").grid(row=0, column=3, padx=5, pady=5, sticky='w')
        ttk.Entry(top_frame, textvariable=self.documento_vars["fecha_documento"], width=15).grid(row=0, column=4, padx=5, pady=5, sticky='w')
        
        # Tipo de Documento (Factura/Albarán)
        ttk.Label(top_frame, text="Documento:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        ttk.Radiobutton(top_frame, text="Factura", variable=self.documento_vars["documento"], value="Factura", command=self.update_totales).grid(row=1, column=1, padx=5, pady=5, sticky='w')
        ttk.Radiobutton(top_frame, text="Albarán", variable=self.documento_vars["documento"], value="Albaran", command=self.update_totales).grid(row=1, column=2, padx=5, pady=5, sticky='w')
        
        # Método de Pago
        ttk.Label(top_frame, text="Método de Pago:").grid(row=1, column=3, padx=5, pady=5, sticky='w')
        metodos_pago = ["Transferencia Bancaria", "Efectivo", "Cheque", "Otro"]
        self.pago_dropdown = ttk.Combobox(top_frame, textvariable=self.documento_vars["metodo_pago"], values=metodos_pago, state='readonly', width=25)
        self.pago_dropdown.grid(row=1, column=4, columnspan=2, padx=5, pady=5, sticky='ew')

        # Cliente/Proveedor
        ttk.Label(top_frame, text="Cliente/Proveedor:").grid(row=2, column=0, padx=5, pady=5, sticky='w')
        self.cliente_dropdown = ttk.Combobox(top_frame, textvariable=self.documento_vars["cliente_nombre"], state="readonly", width=50)
        self.cliente_dropdown.grid(row=2, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
        self.cliente_dropdown.bind("<<ComboboxSelected>>", self.on_cliente_selected)
        self.update_cliente_dropdown()
        
        # IVA y Texto Legal
        # IVA
        ttk.Label(top_frame, text="IVA (%):").grid(row=3, column=3, padx=5, pady=5, sticky='w')
        self.iva_entry = ttk.Entry(top_frame, textvariable=self.documento_vars["iva_porcentaje"], width=10)
        self.iva_entry.grid(row=3, column=4, padx=5, pady=5, sticky='w')
        self.sujeto_pasivo_check = ttk.Checkbutton(top_frame, text="IVA Sujeto Pasivo (Art. 84.Uno.2º LIVA)", variable=self.documento_vars["sujeto_pasivo"], command=self.on_sujeto_pasivo_change)
        self.sujeto_pasivo_check.grid(row=3, column=5, padx=5, pady=5, sticky='w')
        
        # Texto Legal
        ttk.Label(top_frame, text="Texto Legal:").grid(row=4, column=3, padx=5, pady=5, sticky='w')
        ttk.Entry(top_frame, textvariable=self.documento_vars["texto_legal"], width=40).grid(row=4, column=4, columnspan=2, padx=5, pady=5, sticky='ew')

        # Frame de Líneas de Documento
        lineas_frame = ttk.LabelFrame(main_frame, text="Líneas del Documento")
        lineas_frame.pack(padx=5, pady=10, fill='both', expand=True)

        # Treeview para líneas
        self.tree_lineas = ttk.Treeview(lineas_frame, columns=("Tipo", "Desc", "Peso", "Cant", "Unidad", "Precio", "Importe"), show='headings')
        self.tree_lineas.heading("Tipo", text="Tipo Material")
        self.tree_lineas.heading("Desc", text="Descripción")
        self.tree_lineas.heading("Peso", text="Peso (kg)")
        self.tree_lineas.heading("Cant", text="Cantidad")
        self.tree_lineas.heading("Unidad", text="Unidad")
        self.tree_lineas.heading("Precio", text="P. Unitario (€)")
        self.tree_lineas.heading("Importe", text="Importe (€)")
        self.tree_lineas.column("Tipo", width=100)
        self.tree_lineas.column("Desc", width=200)
        self.tree_lineas.column("Peso", width=80, anchor='e')
        self.tree_lineas.column("Cant", width=80, anchor='e')
        self.tree_lineas.column("Unidad", width=80, anchor='center')
        self.tree_lineas.column("Precio", width=100, anchor='e')
        self.tree_lineas.column("Importe", width=100, anchor='e')
        self.tree_lineas.pack(expand=True, fill='both')
        self.tree_lineas.bind('<Double-1>', self.edit_linea_popup) # Doble click para editar

        # Frame para añadir línea
        add_linea_frame = ttk.Frame(lineas_frame)
        add_linea_frame.pack(fill='x', pady=5)
        
        self.linea_vars = {
            "tipo_material": tk.StringVar(),
            "peso_kg": tk.StringVar(value="0.0"),
            "descripcion": tk.StringVar(),
            "cantidad": tk.StringVar(value="0.0"),
            "unidad": tk.StringVar(value="kg"),
            "precio_unitario": tk.StringVar(value="0.0")
        }
        
        ttk.Label(add_linea_frame, text="Tipo Material:").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["tipo_material"], width=15).pack(side='left', padx=5)
        
        ttk.Label(add_linea_frame, text="Desc:").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["descripcion"], width=20).pack(side='left', padx=5)
        
        ttk.Label(add_linea_frame, text="Peso (kg):").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["peso_kg"], width=10).pack(side='left', padx=5)
        
        ttk.Label(add_linea_frame, text="Cant:").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["cantidad"], width=10).pack(side='left', padx=5)
        
        ttk.Label(add_linea_frame, text="Unidad:").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["unidad"], width=5).pack(side='left', padx=5)
        
        ttk.Label(add_linea_frame, text="P. Unitario:").pack(side='left', padx=5)
        ttk.Entry(add_linea_frame, textvariable=self.linea_vars["precio_unitario"], width=10).pack(side='left', padx=5)
        
        ttk.Button(add_linea_frame, text="Añadir Línea", command=self.add_linea).pack(side='left', padx=10)
        ttk.Button(add_linea_frame, text="Eliminar Línea Seleccionada", command=self.remove_linea).pack(side='left', padx=10)

        # Frame de Totales y Botón
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(padx=5, pady=5, fill='x')
        
        self.total_label = ttk.Label(bottom_frame, text="TOTAL: 0.00 €", font=('Arial', 14, 'bold'))
        self.total_label.pack(side='right', padx=20)
        
        ttk.Button(bottom_frame, text="Generar y Guardar Documento", command=self.generate_and_save_documento).pack(side='left', padx=20)
        ttk.Button(bottom_frame, text="Guardar en...", command=self.generate_and_save_documento_custom).pack(side='left', padx=5)
        
        self.update_totales()

    # Función auxiliar para manejar coma/punto
    def parse_float(self, value):
        if isinstance(value, tk.StringVar):
            value = value.get()
        if isinstance(value, str):
            value = value.replace(',', '.')
        try:
            return float(value)
        except ValueError:
            return 0.0

    def update_totales(self, event=None):
        subtotal = sum(linea['importe'] for linea in self.lineas_factura)
        try:
            # La variable iva_porcentaje es un tk.DoubleVar, no un tk.StringVar, por lo que no necesita parse_float
            iva_porcentaje = self.documento_vars["iva_porcentaje"].get()
        except tk.TclError:
            iva_porcentaje = 0.0

        if self.documento_vars["documento"].get() == "Albaran":
            total = subtotal
            self.total_label.config(text=f"SUBTOTAL: {subtotal:.2f} €")
        else:
            if self.documento_vars["sujeto_pasivo"].get():
                iva_porcentaje = 0.0
                total = subtotal
            else:
                total = subtotal * (1 + iva_porcentaje / 100)
            self.total_label.config(text=f"TOTAL: {total:.2f} €")

        self.current_subtotal = subtotal
        self.current_total = total
    def on_sujeto_pasivo_change(self):
        if self.documento_vars["sujeto_pasivo"].get():
            # Guardar el IVA anterior para restaurar
            self.last_iva = self.documento_vars["iva_porcentaje"].get()
            self.documento_vars["iva_porcentaje"].set(0.0)
            self.iva_entry.config(state='disabled')
        else:
            # Restaurar el IVA anterior o el valor por defecto
            self.documento_vars["iva_porcentaje"].set(getattr(self, 'last_iva', 21.0))
            self.iva_entry.config(state='normal')
        
        self.update_totales()

    def update_cliente_dropdown(self):
        tipo_documento = self.documento_vars["tipo"].get()
        # Mapear tipo de documento a tipo de cliente
        tipo_cliente = "Cliente" if tipo_documento == "Venta" else "Proveedor"
        clientes = self.db.get_clientes(tipo=tipo_cliente)
        
        # Corregir el error de inicialización: forzar la carga de clientes al inicio
        if not clientes and self.documento_vars["cliente_nombre"].get() == "--- No hay clientes/proveedores ---":
            self.documento_vars["cliente_nombre"].set("")
            self.documento_vars["cliente_id"].set(0)
            return
        
        self.cliente_map = {f"{c[1]} ({c[2]})": c[0] for c in clientes} # {Nombre (NIF/CIF): id}
        
        self.cliente_dropdown['values'] = list(self.cliente_map.keys())
        
        # Seleccionar el primer elemento si existe, o un placeholder si no
        if self.cliente_dropdown['values']:
            # Intentar mantener la selección si es posible, si no, seleccionar el primero
            current_selection = self.documento_vars["cliente_nombre"].get()
            if current_selection not in self.cliente_map:
                self.documento_vars["cliente_nombre"].set(self.cliente_dropdown['values'][0])
            
            # Asegurar que el cliente_id se actualice
            selected_text = self.documento_vars["cliente_nombre"].get()
            if selected_text in self.cliente_map:
                self.documento_vars["cliente_id"].set(self.cliente_map[selected_text])
            else:
                # Si no hay selección válida (ej. al cambiar de tipo), seleccionar el primero
                self.documento_vars["cliente_nombre"].set(self.cliente_dropdown['values'][0])
                self.documento_vars["cliente_id"].set(self.cliente_map[self.documento_vars["cliente_nombre"].get()])
        else:
            self.documento_vars["cliente_nombre"].set("--- No hay clientes/proveedores ---")
            self.documento_vars["cliente_id"].set(0)

    # Función eliminada por petición del usuario

    def on_cliente_selected(self, event):
        selected_text = self.documento_vars["cliente_nombre"].get()
        if selected_text in self.cliente_map:
            self.documento_vars["cliente_id"].set(self.cliente_map[selected_text])

    def add_linea(self):
        try:
            tipo_material = self.linea_vars["tipo_material"].get()
            peso = self.parse_float(self.linea_vars["peso_kg"])
            desc = self.linea_vars["descripcion"].get()
            cant = self.parse_float(self.linea_vars["cantidad"])
            unidad = self.linea_vars["unidad"].get()
            precio = self.parse_float(self.linea_vars["precio_unitario"])
            
            if not tipo_material or (cant <= 0 and peso <= 0) or precio <= 0:
                messagebox.showerror("Error", "Asegúrese de que el tipo de material, cantidad/peso y precio unitario son válidos.")
                return
            
            # Lógica de precio: Si se introduce peso, el precio unitario se aplica al peso.
            # Si solo se introduce cantidad, el precio unitario se aplica a la cantidad.
            # Si se introducen ambos, se asume que el precio unitario es por peso.
            if peso > 0:
                importe = peso * precio
            else:
                importe = cant * precio
            
            linea = {
                "tipo_material": tipo_material,
                "peso_kg": peso,
                "descripcion": desc,
                "cantidad": cant,
                "unidad": unidad,
                "precio_unitario": precio,
                "importe": importe
            }
            self.lineas_factura.append(linea)
            self.refresh_lineas_tree()
            self.update_totales()
            
            # Limpiar campos de entrada
            self.linea_vars["tipo_material"].set("")
            self.linea_vars["descripcion"].set("")
            self.linea_vars["peso_kg"].set("0.0")
            self.linea_vars["cantidad"].set("0.0")
            self.linea_vars["precio_unitario"].set("0.0")
            
        except tk.TclError:
            messagebox.showerror("Error", "Cantidad o Precio deben ser números válidos.")

    def remove_linea(self):
        selected_item = self.tree_lineas.selection()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione una línea para eliminar.")
            return
        
        # El índice de la línea en self.lineas_factura es el mismo que el índice del item en el treeview
        index = self.tree_lineas.index(selected_item)
        del self.lineas_factura[index]
        self.refresh_lineas_tree()
        self.update_totales()

    def edit_linea_popup(self, event=None):
        selected_item = self.tree_lineas.selection()
        if not selected_item:
            if event is None:
                messagebox.showerror("Error", "Seleccione una línea para editar.")
            return

        index = self.tree_lineas.index(selected_item)
        linea_data = self.lineas_factura[index]

        # Crear ventana emergente
        edit_window = tk.Toplevel(self.master)
        edit_window.title("Editar Línea de Documento")

        # Variables para la edición
        edit_vars = {
            "tipo_material": tk.StringVar(value=linea_data["tipo_material"]),
            "peso_kg": tk.StringVar(value=str(linea_data["peso_kg"])),
            "descripcion": tk.StringVar(value=linea_data["descripcion"]),
            "cantidad": tk.StringVar(value=str(linea_data["cantidad"])),
            "unidad": tk.StringVar(value=linea_data["unidad"]),
            "precio_unitario": tk.StringVar(value=str(linea_data["precio_unitario"]))
        }

        def save_edit():
            try:
                tipo_material = edit_vars["tipo_material"].get()
                peso = self.parse_float(edit_vars["peso_kg"])
                desc = edit_vars["descripcion"].get()
                cant = self.parse_float(edit_vars["cantidad"])
                unidad = edit_vars["unidad"].get()
                precio = self.parse_float(edit_vars["precio_unitario"])

                if not tipo_material or (cant <= 0 and peso <= 0) or precio <= 0:
                    messagebox.showerror("Error", "Asegúrese de que el tipo de material, cantidad/peso y precio unitario son válidos.")
                    return

                # Lógica de precio
                if peso > 0:
                    importe = peso * precio
                else:
                    importe = cant * precio

                # Actualizar la línea original
                self.lineas_factura[index] = {
                    "tipo_material": tipo_material,
                    "peso_kg": peso,
                    "descripcion": desc,
                    "cantidad": cant,
                    "unidad": unidad,
                    "precio_unitario": precio,
                    "importe": importe
                }

                self.refresh_lineas_tree()
                self.update_totales()
                edit_window.destroy()

            except Exception as e:
                messagebox.showerror("Error de Edición", f"Error al guardar la línea: {e}")

        # Construir el formulario de edición
        fields = [
            ("Tipo Material:", "tipo_material"),
            ("Descripción:", "descripcion"),
            ("Peso (kg):", "peso_kg"),
            ("Cantidad:", "cantidad"),
            ("Unidad:", "unidad"),
            ("P. Unitario (€):", "precio_unitario")
        ]

        for i, (label_text, var_name) in enumerate(fields):
            ttk.Label(edit_window, text=label_text).grid(row=i, column=0, padx=5, pady=5, sticky='w')
            ttk.Entry(edit_window, textvariable=edit_vars[var_name], width=30).grid(row=i, column=1, padx=5, pady=5, sticky='ew')

        ttk.Button(edit_window, text="Guardar Cambios", command=save_edit).grid(row=len(fields), column=0, columnspan=2, pady=10)


    def refresh_lineas_tree(self):
        for i in self.tree_lineas.get_children():
            self.tree_lineas.delete(i)
            
        for linea in self.lineas_factura:
            self.tree_lineas.insert('', 'end', values=(
                linea['tipo_material'],
                linea['descripcion'],
                f"{linea['peso_kg']:.2f}",
                f"{linea['cantidad']:.2f}",
                linea['unidad'],
                f"{linea['precio_unitario']:.2f}",
                f"{linea['importe']:.2f}"
            ))

    def generate_and_save_documento(self):
        if not self.lineas_factura:
            messagebox.showerror("Error", "El documento debe contener al menos una línea.")
            return
        
        cliente_id = self.documento_vars["cliente_id"].get()
        if cliente_id == 0:
            messagebox.showerror("Error", "Debe seleccionar un Cliente/Proveedor válido.")
            return

        tipo = self.documento_vars["tipo"].get()
        documento = self.documento_vars["documento"].get()
        fecha = self.documento_vars["fecha_documento"].get() # Usar la fecha seleccionada
        metodo_pago = self.documento_vars["metodo_pago"].get() # Obtener método de pago
        
        # Calcular el número de documento
        numero_documento = self.db.get_next_documento_number(tipo, documento)
        
        # Guardar en la base de datos
        # Convertir valores numéricos a float para evitar errores
        try:
            subtotal = float(self.current_subtotal)
            total = float(self.current_total)
            iva_porcentaje = float(self.documento_vars["iva_porcentaje"].get())
        except (ValueError, TypeError):
            messagebox.showerror("Error", "Error en los valores numéricos del documento.")
            return
        
        documento_id = self.db.add_documento(
            numero_documento=numero_documento,
            tipo=tipo,
            documento=documento,
            fecha=fecha,
            id_cliente=cliente_id,
            subtotal=subtotal,
            iva_porcentaje=iva_porcentaje,
            sujeto_pasivo=self.documento_vars["sujeto_pasivo"].get(),
            total=total,
            texto_legal=self.documento_vars["texto_legal"].get(),
            metodo_pago=metodo_pago, # Añadir método de pago
            lineas=self.lineas_factura
        )
        
        if documento_id is None:
            messagebox.showerror("Error", "Error al guardar el documento. El número de documento ya podría existir.")
            return

        # Obtener los datos completos para generar el PDF
        documento_data = self.db.get_documento_details(documento_id)
        
        # Generar PDF
        try:
            filepath = generate_pdf(documento_data)
            messagebox.showinfo("Éxito", f"{documento.capitalize()} {numero_documento} guardado y PDF generado en:\n{filepath}")
            
            # Limpiar y actualizar
            self.lineas_factura = []
            self.refresh_lineas_tree()
            self.update_totales()
            self.load_historial() # Actualizar la pestaña de historial
            
        except Exception as e:
            messagebox.showerror("Error de PDF", f"Se guardó el documento en la base de datos, pero falló la generación del PDF: {e}")
    
    def generate_and_save_documento_custom(self):
        """Guardar documento con selección de carpeta personalizada"""
        if not self.lineas_factura:
            messagebox.showerror("Error", "El documento debe contener al menos una línea.")
            return
        
        cliente_id = self.documento_vars["cliente_id"].get()
        if cliente_id == 0:
            messagebox.showerror("Error", "Debe seleccionar un Cliente/Proveedor válido.")
            return

        # Solicitar carpeta de destino
        from tkinter import filedialog
        carpeta_destino = filedialog.askdirectory(title="Seleccionar carpeta para guardar el PDF")
        if not carpeta_destino:
            return  # Usuario canceló

        tipo = self.documento_vars["tipo"].get()
        documento = self.documento_vars["documento"].get()
        fecha = self.documento_vars["fecha_documento"].get() # Usar la fecha seleccionada
        metodo_pago = self.documento_vars["metodo_pago"].get() # Obtener método de pago
        
        # Calcular el número de documento
        numero_documento = self.db.get_next_documento_number(tipo, documento)
        
        # Guardar en la base de datos
        try:
            subtotal = float(self.current_subtotal)
            total = float(self.current_total)
            iva_porcentaje = float(self.documento_vars["iva_porcentaje"].get())
        except (ValueError, TypeError):
            messagebox.showerror("Error", "Error en los valores numéricos del documento.")
            return
        
        documento_id = self.db.add_documento(
            numero_documento=numero_documento,
            tipo=tipo,
            documento=documento,
            fecha=fecha,
            id_cliente=cliente_id,
            subtotal=subtotal,
            iva_porcentaje=iva_porcentaje,
            sujeto_pasivo=self.documento_vars["sujeto_pasivo"].get(),
            total=total,
            texto_legal=self.documento_vars["texto_legal"].get(),
            metodo_pago=metodo_pago, # Añadir método de pago
            lineas=self.lineas_factura
        )
        
        if documento_id is None:
            messagebox.showerror("Error", "Error al guardar el documento. El número de documento ya podría existir.")
            return

        # Obtener los datos completos para generar el PDF
        documento_data = self.db.get_documento_details(documento_id)
        
        # Generar PDF en carpeta personalizada
        try:
            filepath = generate_pdf(documento_data, carpeta_destino=carpeta_destino)
            messagebox.showinfo("Éxito", f"{documento.capitalize()} {numero_documento} guardado y PDF generado en:\n{filepath}")
            
            # Limpiar y actualizar
            self.lineas_factura = []
            self.refresh_lineas_tree()
            self.update_totales()
            self.load_historial()
            
        except Exception as e:
            messagebox.showerror("Error de PDF", f"Se guardó el documento en la base de datos, pero falló la generación del PDF: {e}")

    # --- Pestaña de Historial de Documentos ---
    def setup_historial_tab(self):
        # Frame principal
        main_frame = ttk.Frame(self.tab_historial)
        main_frame.pack(padx=10, pady=10, fill='both', expand=True)

        # Treeview para historial
        self.tree_historial = ttk.Treeview(main_frame, columns=("ID", "Número", "Tipo", "Fecha", "Cliente", "Total"), show='headings')
        self.tree_historial.heading("ID", text="ID")
        self.tree_historial.heading("Número", text="Nº Documento")
        self.tree_historial.heading("Tipo", text="Tipo")
        self.tree_historial.heading("Fecha", text="Fecha")
        self.tree_historial.heading("Cliente", text="Cliente/Proveedor")
        self.tree_historial.heading("Total", text="Total (€)")
        self.tree_historial.column("ID", width=50, anchor='center')
        self.tree_historial.column("Número", width=150, anchor='center')
        self.tree_historial.column("Tipo", width=120, anchor='center')
        self.tree_historial.column("Fecha", width=100, anchor='center')
        self.tree_historial.column("Cliente", width=300)
        self.tree_historial.column("Total", width=100, anchor='e')
        self.tree_historial.pack(expand=True, fill='both')
        
        # Botones
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill='x', pady=10)
        
        ttk.Button(button_frame, text="Ver/Regenerar PDF", command=self.regenerate_pdf_from_historial).pack(side='left', padx=10)
        
        self.load_historial()
        
    def load_historial(self):
        for i in self.tree_historial.get_children():
            self.tree_historial.delete(i)
            
        documentos = self.db.get_documentos()
        for doc in documentos:
            # doc: (id, numero_documento, tipo, documento, fecha, id_cliente, subtotal, iva_porcentaje, total, texto_legal, sujeto_pasivo)
            cliente = self.db.get_cliente_by_id(doc[5])
            cliente_nombre = cliente[1] if cliente else "Desconocido"
            
            self.tree_historial.insert('', 'end', values=(
                doc[0],
                doc[1],
                f"{doc[3]} de {doc[2]}",
                doc[4],
                cliente_nombre,
                f"{doc[8]:.2f}"
            ))

    def regenerate_pdf_from_historial(self):
        selected_item = self.tree_historial.selection()
        if not selected_item:
            messagebox.showerror("Error", "Seleccione un documento del historial.")
            return
        
        # Obtener el ID del documento (primer valor de la tupla)
        documento_id = self.tree_historial.item(selected_item, 'values')[0]
        
        documento_data = self.db.get_documento_details(documento_id)
        
        if not documento_data:
            messagebox.showerror("Error", "No se encontraron detalles para este documento.")
            return
            
        try:
            filepath = generate_pdf(documento_data)
            messagebox.showinfo("Éxito", f"PDF del documento {documento_data['numero_documento']} regenerado en:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Error de PDF", f"Falló la generación del PDF: {e}")

    # --- Pestaña de Configuración de Empresa ---
    def setup_config_empresa_tab(self):
        # Cargar configuración actual
        empresa_config = self.db.get_configuracion_empresa()
        
        # Variables de entrada
        self.empresa_vars = {
            "nombre": tk.StringVar(value=empresa_config[1] if empresa_config else ""),
            "nif_cif": tk.StringVar(value=empresa_config[2] if empresa_config else ""),
            "direccion": tk.StringVar(value=empresa_config[3] if empresa_config else ""),
            "telefono": tk.StringVar(value=empresa_config[4] if empresa_config else ""),
            "email": tk.StringVar(value=empresa_config[5] if empresa_config else ""),
            "carpeta_documentos": tk.StringVar(value=empresa_config[6] if empresa_config and len(empresa_config) > 6 and empresa_config[6] else "")
        }
        
        # Marco principal
        frame_form = ttk.LabelFrame(self.tab_config_empresa, text="Datos de la Empresa", padding=10)
        frame_form.pack(fill='x', padx=10, pady=10)
        
        # Formulario
        ttk.Label(frame_form, text="Nombre/Razón Social:").grid(row=0, column=0, sticky='w', pady=5)
        ttk.Entry(frame_form, textvariable=self.empresa_vars["nombre"], width=50).grid(row=0, column=1, pady=5)
        
        ttk.Label(frame_form, text="NIF/CIF:").grid(row=1, column=0, sticky='w', pady=5)
        ttk.Entry(frame_form, textvariable=self.empresa_vars["nif_cif"], width=50).grid(row=1, column=1, pady=5)
        
        ttk.Label(frame_form, text="Dirección:").grid(row=2, column=0, sticky='w', pady=5)
        ttk.Entry(frame_form, textvariable=self.empresa_vars["direccion"], width=50).grid(row=2, column=1, pady=5)
        
        ttk.Label(frame_form, text="Teléfono:").grid(row=3, column=0, sticky='w', pady=5)
        ttk.Entry(frame_form, textvariable=self.empresa_vars["telefono"], width=50).grid(row=3, column=1, pady=5)
        
        ttk.Label(frame_form, text="Email:").grid(row=4, column=0, sticky='w', pady=5)
        ttk.Entry(frame_form, textvariable=self.empresa_vars["email"], width=50).grid(row=4, column=1, pady=5)
        
        # Carpeta de documentos
        ttk.Label(frame_form, text="Carpeta de Documentos:").grid(row=5, column=0, sticky='w', pady=5)
        carpeta_frame = ttk.Frame(frame_form)
        carpeta_frame.grid(row=5, column=1, pady=5, sticky='ew')
        ttk.Entry(carpeta_frame, textvariable=self.empresa_vars["carpeta_documentos"], width=40).pack(side='left', fill='x', expand=True)
        ttk.Button(carpeta_frame, text="Examinar...", command=self.browse_carpeta_documentos).pack(side='left', padx=5)
        
        # Botón de guardar
        ttk.Button(frame_form, text="Guardar Configuración", command=self.save_config_empresa).grid(row=6, column=0, columnspan=2, pady=20)
        
        # Información adicional
        info_text = "Estos datos se utilizarán en todas las facturas y albaranes generados.\nAsegúrese de que la información sea correcta antes de guardar."
        ttk.Label(self.tab_config_empresa, text=info_text, foreground="gray").pack(pady=10)
    
    def browse_carpeta_documentos(self):
        from tkinter import filedialog
        carpeta = filedialog.askdirectory(title="Seleccionar carpeta para guardar documentos")
        if carpeta:
            self.empresa_vars["carpeta_documentos"].set(carpeta)
    
    def save_config_empresa(self):
        nombre = self.empresa_vars["nombre"].get().strip()
        nif_cif = self.empresa_vars["nif_cif"].get().strip()
        direccion = self.empresa_vars["direccion"].get().strip()
        telefono = self.empresa_vars["telefono"].get().strip()
        email = self.empresa_vars["email"].get().strip()
        carpeta_documentos = self.empresa_vars["carpeta_documentos"].get().strip()
        
        if not nombre or not nif_cif:
            messagebox.showerror("Error", "El nombre y el NIF/CIF son obligatorios.")
            return
        
        if self.db.update_configuracion_empresa(nombre, nif_cif, direccion, telefono, email, carpeta_documentos):
            messagebox.showinfo("Éxito", "Configuración de la empresa actualizada correctamente.")
        else:
            messagebox.showerror("Error", "No se pudo actualizar la configuración de la empresa.")

if __name__ == '__main__':
    main()

