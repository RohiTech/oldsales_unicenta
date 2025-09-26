import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
from datetime import datetime
import mysql.connector
import uuid

# ==============================================================================
#                               CONFIGURACIÓN DE BASE DE DATOS
# ==============================================================================
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "unicenta*",
    "database": "unicentaopos",
    "port": 3306
}

# ==============================================================================
#                               FUNCIONES DE BASE DE DATOS
# ==============================================================================

def conectar():
    """Establece una conexión a la base de datos."""
    return mysql.connector.connect(**DB_CONFIG)

def buscar_clientes_db(texto):
    """
    Busca clientes en la base de datos por identificación (searchkey) o nombre.
    Retorna una lista de tuplas (searchkey, name).
    """
    cnx = conectar()
    cur = cnx.cursor()
    cur.execute("""
        SELECT searchkey, name FROM customers
        WHERE searchkey LIKE %s OR name LIKE %s
        ORDER BY name
    """, (f"%{texto}%", f"%{texto}%"))
    rows = cur.fetchall()
    cnx.close()
    return rows

def buscar_productos_db(texto):
    """
    Busca productos en la base de datos por código o nombre.
    Retorna una lista de tuplas (code, name, pricebuy).
    """
    cnx = conectar()
    cur = cnx.cursor()
    cur.execute("""
        SELECT code, name, pricebuy FROM products
        WHERE code LIKE %s OR name LIKE %s
        ORDER BY name
    """, (f"%{texto}%", f"%{texto}%"))
    rows = cur.fetchall()
    cnx.close()
    return rows

def buscar_categorias_db(texto):
    """
    Busca categorías en la base de datos por nombre.
    Retorna una lista de tuplas (id, name).
    """
    cnx = conectar()
    cur = cnx.cursor()
    cur.execute("""
        SELECT id, name FROM categories
        WHERE name LIKE %s
        ORDER BY name
    """, (f"%{texto}%",))
    rows = cur.fetchall()
    cnx.close()
    return rows

def guardar_venta():
    """
    Guarda la información de la venta, cliente, producto y categoría en la base de datos.
    Crea nuevos registros si no existen.
    """
    try:
        # 1. Obtener y validar datos de la interfaz
        fecha = f"{fecha_cal.get_date()} {hora_var.get()}"
        identificacion = ident_var.get().strip()
        nombre = nombre_var.get().strip()
        codigo = codigo_var.get().strip()
        descripcion = desc_var.get().strip()
        categoria = cat_name_var.get().strip()
        precio = float(precio_var.get())
        cantidad = float(cant_var.get())
        subtotal = round(precio * cantidad, 2)
    except ValueError as e:
        messagebox.showerror("Error de Datos", f"Verifica los campos numéricos (precio, cantidad): {e}")
        return
    except Exception as e:
        messagebox.showerror("Error", f"Ocurrió un error al obtener los datos: {e}")
        return

    if not all([identificacion, nombre, codigo, descripcion, categoria, str(precio), str(cantidad)]):
        messagebox.showwarning("Campos Vacíos", "Por favor, completa todos los campos de la venta.")
        return

    try:
        cnx = conectar()
        cur = cnx.cursor()

        # 2. Gestionar Cliente (buscar o insertar)
        cur.execute("SELECT id FROM customers WHERE searchkey=%s", (identificacion,))
        row = cur.fetchone()
        if not row:
            cliente_id = str(uuid.uuid4())
            cur.execute(
                "INSERT INTO customers (id, searchkey, name) VALUES (%s, %s, %s)",
                (cliente_id, identificacion, nombre)
            )
        else:
            cliente_id = row[0]

        # 3. Gestionar Categoría (buscar o insertar)
        cur.execute("SELECT id FROM categories WHERE name=%s", (categoria,))
        row = cur.fetchone()
        if not row:
            categoria_id = str(uuid.uuid4())
            cur.execute(
                "INSERT INTO categories (id, name) VALUES (%s, %s)",
                (categoria_id, categoria)
            )
        else:
            categoria_id = row[0]

        # 4. Gestionar Producto (buscar o insertar)
        cur.execute("SELECT id FROM products WHERE code=%s", (codigo,))
        row = cur.fetchone()
        if not row:
            producto_id = str(uuid.uuid4())
            cur.execute(
                "INSERT INTO products (id, code, name, category, pricebuy) VALUES (%s, %s, %s, %s, %s)",
                (producto_id, codigo, descripcion, categoria_id, precio)
            )
        else:
            producto_id = row[0]

        # 5. Insertar Recibo (Receipts)
        ticket_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO receipts (id, datenew, person, money)
            VALUES (%s, %s, %s, %s)
        """, (ticket_id, fecha, cliente_id, subtotal))

        # 6. Insertar Línea de Recibo (Ticketlines)
        cur.execute("""
            INSERT INTO ticketlines (ticket, product, units, price)
            VALUES (%s, %s, %s, %s)
        """, (ticket_id, producto_id, cantidad, precio))

        cnx.commit()
        cnx.close()
        messagebox.showinfo("Éxito", "Venta guardada correctamente.")
    except mysql.connector.Error as err:
        messagebox.showerror("Error de Base de Datos", f"No se pudo guardar la venta: {err}")
    except Exception as e:
        messagebox.showerror("Error Inesperado", f"Ocurrió un error inesperado al guardar la venta: {e}")

# ==============================================================================
#                               VENTANAS DE BÚSQUEDA SECUNDARIAS
# ==============================================================================

def ventana_buscar_cliente():
    """Crea una ventana para buscar y seleccionar clientes existentes."""
    win = tk.Toplevel(root)
    win.title("Buscar Cliente")
    win.geometry("400x300")
    win.transient(root) # Hace que la ventana de búsqueda sea dependiente de la principal
    win.grab_set()      # Bloquea la interacción con la ventana principal

    tk.Label(win, text="Buscar:").pack(pady=2)
    entry = tk.Entry(win)
    entry.pack(fill="x", padx=5)

    cols = ("Identificación", "Nombre")
    tree = ttk.Treeview(win, columns=cols, show="headings")
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=150, anchor="center") # Ajustar ancho de columna
    tree.pack(expand=True, fill="both", padx=5, pady=5)

    def filtrar(*_):
        """Filtra la lista de clientes en el Treeview."""
        tree.delete(*tree.get_children())
        for r in buscar_clientes_db(entry.get()):
            tree.insert("", "end", values=r)

    entry.bind("<KeyRelease>", filtrar)
    filtrar() # Cargar al inicio

    def elegir(_):
        """Selecciona un cliente del Treeview y lo envía a la ventana principal."""
        sel = tree.focus()
        if sel:
            values = tree.item(sel)["values"]
            ident_var.set(values[0])
            nombre_var.set(values[1])
            win.destroy()
        else:
            messagebox.showwarning("Selección", "Por favor, selecciona un cliente.")

    tree.bind("<Double-1>", elegir) # Doble clic para elegir
    tk.Button(win, text="Seleccionar", command=elegir).pack(pady=5) # Botón de seleccionar

def ventana_buscar_producto():
    """Crea una ventana para buscar y seleccionar productos existentes."""
    win = tk.Toplevel(root)
    win.title("Buscar Producto")
    win.geometry("450x300") # Aumentar un poco el ancho
    win.transient(root)
    win.grab_set()

    tk.Label(win, text="Buscar:").pack(pady=2)
    entry = tk.Entry(win)
    entry.pack(fill="x", padx=5)

    cols = ("Código", "Descripción", "Precio Compra")
    tree = ttk.Treeview(win, columns=cols, show="headings")
    for i, c in enumerate(cols):
        tree.heading(c, text=c)
        if i == 0: tree.column(c, width=100, anchor="center")
        elif i == 1: tree.column(c, width=200, anchor="w")
        else: tree.column(c, width=100, anchor="e")
    tree.pack(expand=True, fill="both", padx=5, pady=5)

    def filtrar(*_):
        """Filtra la lista de productos en el Treeview."""
        tree.delete(*tree.get_children())
        for r in buscar_productos_db(entry.get()):
            tree.insert("", "end", values=r)

    entry.bind("<KeyRelease>", filtrar)
    filtrar()

    def elegir(_):
        """Selecciona un producto del Treeview y lo envía a la ventana principal."""
        sel = tree.focus()
        if sel:
            values = tree.item(sel)["values"]
            codigo_var.set(values[0])
            desc_var.set(values[1])
            precio_var.set(values[2])
            win.destroy()
        else:
            messagebox.showwarning("Selección", "Por favor, selecciona un producto.")

    tree.bind("<Double-1>", elegir)
    tk.Button(win, text="Seleccionar", command=elegir).pack(pady=5)

def ventana_buscar_categoria():
    """Crea una ventana para buscar y seleccionar categorías existentes."""
    win = tk.Toplevel(root)
    win.title("Buscar / Crear Categoría")
    win.geometry("400x300")
    win.transient(root)
    win.grab_set()

    tk.Label(win, text="Buscar:").pack(pady=2)
    entry = tk.Entry(win)
    entry.pack(fill="x", padx=5)

    cols = ("ID", "Nombre")
    tree = ttk.Treeview(win, columns=cols, show="headings")
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=180, anchor="center")
    tree.pack(expand=True, fill="both", padx=5, pady=5)

    def filtrar(*_):
        """Filtra la lista de categorías en el Treeview."""
        tree.delete(*tree.get_children())
        for r in buscar_categorias_db(entry.get()):
            tree.insert("", "end", values=r)

    entry.bind("<KeyRelease>", filtrar)
    filtrar()

    def elegir(_):
        """Selecciona una categoría del Treeview y lo envía a la ventana principal."""
        sel = tree.focus()
        if sel:
            values = tree.item(sel)["values"]
            cat_id_var.set(values[0])
            cat_name_var.set(values[1])
            win.destroy()
        else:
            messagebox.showwarning("Selección", "Por favor, selecciona una categoría.")

    tree.bind("<Double-1>", elegir)
    tk.Button(win, text="Seleccionar", command=elegir).pack(pady=5)

# ==============================================================================
#                               INTERFAZ PRINCIPAL
# ==============================================================================

# 1. Configuración de la Ventana Principal
root = tk.Tk()
root.title("Registro de Ventas Históricas")
root.geometry("650x450")
root.resizable(True, True) # Permitir redimensionar la ventana

# Configurar el grid para que las filas y columnas se expandan
for i in range(12):
    root.rowconfigure(i, weight=1)
for j in range(4):
    root.columnconfigure(j, weight=1)

# 2. Variables de Control
ident_var = tk.StringVar()
nombre_var = tk.StringVar()
codigo_var = tk.StringVar()
desc_var = tk.StringVar()
precio_var = tk.DoubleVar(value=0.0) # Inicializar con 0.0
cant_var = tk.DoubleVar(value=0.0)   # Inicializar con 0.0
sub_var = tk.DoubleVar(value=0.0)   # Inicializar con 0.0
hora_var = tk.StringVar(value=datetime.now().strftime("%H:%M"))
cat_id_var = tk.StringVar()
cat_name_var = tk.StringVar()

# 3. Función para Calcular Subtotal
def calc_sub(*_):
    """Calcula el subtotal automáticamente cuando cambian precio o cantidad."""
    try:
        sub_var.set(round(precio_var.get() * cant_var.get(), 2))
    except Exception:
        sub_var.set(0.0) # En caso de error (ej. campo vacío), el subtotal es 0

# Asociar la función de cálculo a los cambios de las variables
precio_var.trace_add("write", calc_sub)
cant_var.trace_add("write", calc_sub)

# 4. Creación de Widgets y Disposición (Grid Layout)

# Fila 0: Fecha y Hora
tk.Label(root, text="Fecha de Venta:", anchor="e").grid(row=0, column=0, sticky="ew", padx=5, pady=5)
fecha_cal = DateEntry(root, width=12, background="darkblue",
                      foreground="white", date_pattern="yyyy-mm-dd",
                      locale='es_ES', # Establecer el locale para el calendario
                      borderwidth=2)
fecha_cal.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
tk.Label(root, text="Hora (HH:MM):", anchor="e").grid(row=0, column=2, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=hora_var, justify="center").grid(row=0, column=3, sticky="nsew", padx=5, pady=5)

# Fila 1: ID Cliente y Botón Buscar Cliente
tk.Label(root, text="ID Cliente:", anchor="e").grid(row=1, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=ident_var).grid(row=1, column=1, sticky="nsew", padx=5, pady=5)
tk.Button(root, text="Buscar Cliente", command=ventana_buscar_cliente).grid(row=1, column=2, columnspan=2, sticky="nsew", padx=5, pady=5)

# Fila 2: Nombre Cliente
tk.Label(root, text="Nombre Cliente:", anchor="e").grid(row=2, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=nombre_var).grid(row=2, column=1, columnspan=3, sticky="nsew", padx=5, pady=5)

# Fila 3: Código Producto y Botón Buscar Producto
tk.Label(root, text="Código Producto:", anchor="e").grid(row=3, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=codigo_var).grid(row=3, column=1, sticky="nsew", padx=5, pady=5)
tk.Button(root, text="Buscar Producto", command=ventana_buscar_producto).grid(row=3, column=2, columnspan=2, sticky="nsew", padx=5, pady=5)

# Fila 4: Descripción Producto
tk.Label(root, text="Descripción:", anchor="e").grid(row=4, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=desc_var).grid(row=4, column=1, columnspan=3, sticky="nsew", padx=5, pady=5)

# Fila 5: Categoría y Botón Buscar/Crear Categoría
tk.Label(root, text="Categoría:", anchor="e").grid(row=5, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=cat_name_var).grid(row=5, column=1, sticky="nsew", padx=5, pady=5)
tk.Button(root, text="Buscar/Crear Categoría", command=ventana_buscar_categoria).grid(row=5, column=2, columnspan=2, sticky="nsew", padx=5, pady=5)

# Fila 6: Precio Unitario y Cantidad
tk.Label(root, text="Precio Unitario:", anchor="e").grid(row=6, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=precio_var).grid(row=6, column=1, sticky="nsew", padx=5, pady=5)
tk.Label(root, text="Cantidad:", anchor="e").grid(row=6, column=2, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=cant_var).grid(row=6, column=3, sticky="nsew", padx=5, pady=5)

# Fila 7: Subtotal (solo lectura)
tk.Label(root, text="Subtotal:", anchor="e").grid(row=7, column=0, sticky="ew", padx=5, pady=5)
tk.Entry(root, textvariable=sub_var, state="readonly").grid(row=7, column=1, sticky="nsew", padx=5, pady=5)

# Fila 9: Botón Guardar Venta
tk.Button(root, text="Guardar Venta", command=guardar_venta,
          font=("Arial", 12, "bold"), bg="#4CAF50", fg="white").grid(row=9, column=0, columnspan=4, pady=15, padx=10, sticky="nsew")

# 5. Iniciar el Loop Principal de Tkinter
root.mainloop()