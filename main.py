import os
import time
import shutil
import glob
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.action_chains import ActionChains
import json
import re

# Importar opciones específicas para cada navegador
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions

# Importar webdriver-manager para gestión automática de drivers
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from webdriver_manager.firefox import GeckoDriverManager

# ================= CONFIGURACIÓN DEL USUARIO =================

URL_WEB = "https://muisca.dian.gov.co/WebIdentidadLogin/?ideRequest=eyJjbGllbnRJZCI6IldvMGFLQWxCN3ZSUF8xNmZyUEkxeDlacGhCRWEiLCJyZWRpcmVjdF91cmkiOiJodHRwOi8vbXVpc2NhLmRpYW4uZ292LmNvL0lkZW50aWRhZFJlc3RfTG9naW5GaWx0cm8vYXBpL3N0cy92MS9hdXRoL2NhbGxiYWNrP3JlZGlyZWN0X3VyaT1odHRwJTNBJTJGJTJGbXVpc2NhLmRpYW4uZ292LmNvJTJGV2ViQXJxdWl0ZWN0dXJhJTJGRGVmTG9naW4uZmFjZXMiLCJyZXNwb25zZVR5cGUiOiIiLCJzY29wZSI6IiIsInN0YXRlIjoiIiwibm9uY2UiOiIiLCJwYXJhbXMiOnsidGlwb1VzdWFyaW8iOiJtdWlzY2EifX0%3D"

CARPETA_TEMP_DESCARGAS = os.path.join(os.getcwd(), "temp_downloads")
CARPETA_SALIDA = os.path.join(os.getcwd(), "Documentos_Organizados")
ARCHIVO_PROGRESO = os.path.join(os.getcwd(), "progreso_descargas.json")

# Configuración de reintentos
REINTENTOS_DESCARGA = 5  # 5 reintentos automáticos para descargas
REINTENTOS_PROCESAMIENTO = 5  # 5 intentos para procesar cada radicado
TIMEOUT_DESCARGA = 60
TIEMPO_ESPERA_ENTRE_RADICADOS = 3

# ================= CONFIGURACIÓN DE SELECTORES WEB =================

SELECTORES_DENUNCIAS_FISCALIZACION = [
    {"nombre": "Onclick con ID específico id34325", "tipo": By.XPATH, "selector": "//a[contains(@onclick, 'vistaMenuUsuario:frmMenuUsuario:_id28:id34325')]"},
    {"nombre": "Onclick + Texto", "tipo": By.XPATH, "selector": "//a[contains(@onclick, 'ejecutarEvento_vistaMenuUsuario') and contains(normalize-space(.), 'Denuncias') and contains(normalize-space(.), 'Fiscalización')]"},
]

SELECTORES_MUISCA = [
    {"nombre": "Texto exacto 'DIAN-MUISCA'", "tipo": By.XPATH, "selector": "//a[normalize-space(text())='DIAN-MUISCA']"},
    {"nombre": "Texto parcial MUISCA", "tipo": By.XPATH, "selector": "//a[contains(text(), 'MUISCA')]"},
]

SELECTORES_DENUNCIAS_FISCALIZACION_MUISCA = [
    {"nombre": "Span con clase ui-menuitem-text + texto", "tipo": By.XPATH, "selector": "//span[@class='ui-menuitem-text ui-menuitem-outline' and contains(normalize-space(.), 'Denuncias') and contains(normalize-space(.), 'Fiscalización')]"},
    {"nombre": "Span con role menuitem + texto", "tipo": By.XPATH, "selector": "//span[@role='menuitem' and contains(text(), 'Denuncias') and contains(text(), 'Fiscalización')]"},
]

SELECTORES_GENERACION_REPORTES = [
    {"nombre": "Span ui-menuitem-text + texto exacto", "tipo": By.XPATH, "selector": "//span[@class='ui-menuitem-text' and @role='menuitem' and contains(normalize-space(.), 'Generación') and contains(normalize-space(.), 'Reportes')]"},
    {"nombre": "Span con role menuitem", "tipo": By.XPATH, "selector": "//span[@role='menuitem' and contains(text(), 'Generación') and contains(text(), 'Reportes')]"},
]

SELECTORES_DROPDOWN_REPORTES = [
    {"nombre": "Label por ID", "tipo": By.ID, "selector": "reportes:frmReporte:idReporte_label"},
    {"nombre": "Label ui-selectonemenu-label", "tipo": By.XPATH, "selector": "//label[contains(@class, 'ui-selectonemenu-label') and contains(@id, 'idReporte_label')]"},
]

SELECTORES_OPCION_DROPDOWN_REPORTE = [
    {"nombre": "Li por ID", "tipo": By.ID, "selector": "reportes:frmReporte:idReporte_10"},
    {"nombre": "Li por data-label", "tipo": By.XPATH, "selector": "//li[@data-label='Formato Recepción de Denuncias']"},
]

SELECTORES_CAMPO_RADICADO = [
    {"nombre": "Input por ID consultadenuncias:frmReporte:radicado", "tipo": By.ID, "selector": "consultadenuncias:frmReporte:radicado"},
    {"nombre": "Input por name", "tipo": By.NAME, "selector": "consultadenuncias:frmReporte:radicado"},
    {"nombre": "Input con ID parcial 'radicado'", "tipo": By.XPATH, "selector": "//input[contains(@id, 'radicado')]"},
]

SELECTORES_BOTON_GENERAR_REPORTE = [
    {"nombre": "Span ui-button-text", "tipo": By.XPATH, "selector": "//span[@class='ui-button-text ui-c' and text()='Generar Formato']"},
    {"nombre": "Span con texto Generar Formato", "tipo": By.XPATH, "selector": "//span[contains(@class, 'ui-button-text') and contains(text(), 'Generar Formato')]"},
]

# ================= FUNCIONES DE ANÁLISIS DE ARCHIVOS =================

def extraer_radicado_de_nombre_archivo(nombre_archivo):
    """
    Extrae el número de radicado del nombre del archivo.
    Formato esperado: nombreOriginal_RADICADO.ext
    Ejemplo: FormatoRecepcion_202501310001.pdf -> 202501310001
    """
    try:
        # Eliminar la extensión
        nombre_sin_ext = os.path.splitext(nombre_archivo)[0]
        
        # Buscar el patrón: texto_NUMERO
        # El radicado está después del último guion bajo
        if '_' not in nombre_sin_ext:
            return None
            
        partes = nombre_sin_ext.split('_')
        radicado = partes[-1]  # Último elemento después del guion bajo
        
        # Verificar que sea un número (radicado válido)
        # Eliminar espacios en blanco
        radicado = radicado.strip()
        
        if radicado.isdigit() and len(radicado) > 0:
            # print(f"         DEBUG: Archivo '{nombre_archivo}' → Radicado extraído: '{radicado}'")
            return radicado
        else:
            # print(f"         DEBUG: Archivo '{nombre_archivo}' → No es un radicado válido: '{radicado}'")
            pass
    except Exception as e:
        print(f"         DEBUG: Error extrayendo radicado de '{nombre_archivo}': {e}")
    return None

def analizar_archivos_descargados(carpeta_salida, df):
    """
    Analiza SOLO las carpetas de responsables que están en el dataset.
    Retorna un diccionario: {responsable_limpio: [lista_de_radicados]}
    """
    radicados_descargados = {}
    
    if not os.path.exists(carpeta_salida):
        print(f"   ℹ️ La carpeta '{carpeta_salida}' no existe aún")
        return radicados_descargados
    
    print(f"\n   🔍 Escaneando carpeta: {carpeta_salida}")
    
    # Obtener lista ÚNICA de responsables del dataset
    responsables_dataset = df['Responsable'].unique()
    print(f"   📊 Responsables en el dataset: {len(responsables_dataset)}")
    
    # Limpiar nombres de responsables (igual que lo hace el robot al crear carpetas)
    responsables_limpios = {}
    for responsable in responsables_dataset:
        nombre_limpio = limpiar_nombre(str(responsable).strip())
        responsables_limpios[nombre_limpio] = str(responsable).strip()
    
    print(f"\n   📁 Buscando carpetas de responsables del dataset...")
    
    carpetas_encontradas = 0
    carpetas_no_encontradas = []
    
    for nombre_carpeta, nombre_original in responsables_limpios.items():
        ruta_carpeta = os.path.join(carpeta_salida, nombre_carpeta)
        
        if os.path.exists(ruta_carpeta) and os.path.isdir(ruta_carpeta):
            carpetas_encontradas += 1
            print(f"\n      ✅ Carpeta encontrada: {nombre_carpeta}")
            print(f"         Responsable original: {nombre_original}")
            
            radicados_en_carpeta = []
            
            # Buscar todos los archivos en la carpeta del responsable
            try:
                archivos = os.listdir(ruta_carpeta)
                
                if not archivos:
                    print(f"         ℹ️ Carpeta vacía - sin archivos")
                    continue
                
                print(f"         📄 Archivos encontrados: {len(archivos)}")
                
                for archivo in archivos:
                    radicado = extraer_radicado_de_nombre_archivo(archivo)
                    if radicado:
                        radicados_en_carpeta.append(radicado)
                
                if radicados_en_carpeta:
                    radicados_descargados[nombre_carpeta] = radicados_en_carpeta
                    print(f"         ✅ Radicados extraídos: {len(radicados_en_carpeta)}")
                    if len(radicados_en_carpeta) <= 5:
                        print(f"            Radicados: {radicados_en_carpeta}")
                    else:
                        print(f"            Primeros 5: {radicados_en_carpeta[:5]}")
                        print(f"            Total: {len(radicados_en_carpeta)}")
                else:
                    print(f"         ⚠️ No se pudieron extraer radicados de los archivos")
                    print(f"         💡 Verifica que los archivos tengan formato: nombre_RADICADO.ext")
            
            except Exception as e:
                print(f"         ❌ Error al leer carpeta: {e}")
        else:
            carpetas_no_encontradas.append(nombre_original)
    
    print(f"\n   📊 Resumen de carpetas:")
    print(f"      ✅ Encontradas: {carpetas_encontradas}")
    print(f"      ❌ No encontradas: {len(carpetas_no_encontradas)}")
    
    if carpetas_no_encontradas:
        print(f"\n   ℹ️ Carpetas no encontradas (sin archivos descargados):")
        for resp in carpetas_no_encontradas:
            nombre_limpio = limpiar_nombre(resp)
            print(f"      • {resp} → carpeta esperada: '{nombre_limpio}'")
    
    print(f"\n   📊 Total de responsables con archivos descargados: {len(radicados_descargados)}")
    
    return radicados_descargados

def generar_reporte_analisis(df, radicados_descargados):
    """
    Genera un reporte detallado comparando el dataset con los archivos descargados.
    Retorna: (radicados_pendientes, estadisticas)
    """
    print("\n" + "="*70)
    print("🔍 ANÁLISIS DE ARCHIVOS DESCARGADOS VS DATASET")
    print("="*70)
    
    radicados_pendientes = []
    estadisticas = {
        "total_dataset": len(df),
        "ya_descargados": 0,
        "pendientes": 0,
        "por_responsable": {}
    }
    
    for index, row in df.iterrows():
        responsable = str(row['Responsable']).strip()
        radicado = str(row['Radicado']).strip()
        
        # Limpiar nombre del responsable (igual que lo hace el robot)
        nombre_carpeta_safe = limpiar_nombre(responsable)
        
        # Verificar si el radicado ya fue descargado
        radicado_encontrado = False
        
        if nombre_carpeta_safe in radicados_descargados:
            if radicado in radicados_descargados[nombre_carpeta_safe]:
                radicado_encontrado = True
                estadisticas["ya_descargados"] += 1
        
        # Actualizar estadísticas por responsable
        if responsable not in estadisticas["por_responsable"]:
            estadisticas["por_responsable"][responsable] = {
                "total": 0,
                "descargados": 0,
                "pendientes": 0,
                "nombre_carpeta": nombre_carpeta_safe
            }
        
        estadisticas["por_responsable"][responsable]["total"] += 1
        
        if radicado_encontrado:
            estadisticas["por_responsable"][responsable]["descargados"] += 1
        else:
            estadisticas["por_responsable"][responsable]["pendientes"] += 1
            radicados_pendientes.append(index)
            estadisticas["pendientes"] += 1
    
    # Mostrar reporte
    print(f"\n📊 RESUMEN GENERAL:")
    print(f"   📋 Total de radicados en dataset: {estadisticas['total_dataset']}")
    print(f"   ✅ Ya descargados: {estadisticas['ya_descargados']}")
    print(f"   ⏳ Pendientes de descargar: {estadisticas['pendientes']}")
    
    if estadisticas['ya_descargados'] > 0:
        porcentaje = (estadisticas['ya_descargados'] / estadisticas['total_dataset']) * 100
        print(f"   📈 Progreso: {porcentaje:.1f}%")
    
    print(f"\n📁 DETALLE POR RESPONSABLE (solo los del dataset):")
    print(f"{'─'*70}")
    
    # Ordenar responsables por nombre para mejor visualización
    responsables_ordenados = sorted(estadisticas["por_responsable"].items())
    
    for responsable, stats in responsables_ordenados:
        if stats["total"] > 0:
            porcentaje_resp = (stats["descargados"] / stats["total"]) * 100
            icono = "✅" if stats["pendientes"] == 0 else "⏳"
            
            print(f"\n   {icono} {responsable}")
            print(f"      Carpeta: '{stats['nombre_carpeta']}'")
            print(f"      Total: {stats['total']} | Descargados: {stats['descargados']} | Pendientes: {stats['pendientes']} ({porcentaje_resp:.0f}%)")
            
            # Mostrar barra de progreso visual
            barra_total = 20
            barra_completa = int((stats['descargados'] / stats['total']) * barra_total)
            barra_vacia = barra_total - barra_completa
            barra = "█" * barra_completa + "░" * barra_vacia
            print(f"      [{barra}]")
    
    print("="*70 + "\n")
    
    return radicados_pendientes, estadisticas

# ================= FUNCIONES DE PROGRESO =================

def guardar_progreso(radicados_procesados, radicados_exitosos, radicados_fallidos):
    """Guarda el progreso actual en un archivo JSON"""
    progreso = {
        "fecha": time.strftime("%Y-%m-%d %H:%M:%S"),
        "procesados": radicados_procesados,
        "exitosos": radicados_exitosos,
        "fallidos": radicados_fallidos
    }
    try:
        with open(ARCHIVO_PROGRESO, 'w', encoding='utf-8') as f:
            json.dump(progreso, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"⚠️ No se pudo guardar el progreso: {e}")

def cargar_progreso():
    """Carga el progreso guardado"""
    if os.path.exists(ARCHIVO_PROGRESO):
        try:
            with open(ARCHIVO_PROGRESO, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return None
    return None

# ================= FUNCIONES DE UTILIDAD =================

def limpiar_nombre(nombre):
    """Elimina caracteres inválidos para nombres de carpeta/archivo"""
    return "".join([c for c in nombre if c.isalnum() or c in (' ', '.', '_', '-')]).strip()

def seleccionar_archivo():
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    print("📂 Abriendo ventana de selección de archivo...")
    ruta_archivo = filedialog.askopenfilename(
        title="Seleccionar archivo de radicados",
        filetypes=[("Archivos de Excel", "*.xlsx"), ("Archivos de Texto", "*.txt"), ("Archivos CSV", "*.csv")]
    )
    root.destroy()
    return ruta_archivo

def seleccionar_navegador_ui():
    root = tk.Tk()
    root.title("Configuración del Robot")
    root.geometry("300x150")
    root.attributes('-topmost', True)
    eleccion = tk.StringVar(value="Chrome")
    tk.Label(root, text="Selecciona tu navegador preferido:", pady=10).pack()
    combo = ttk.Combobox(root, textvariable=eleccion, values=["Chrome", "Edge", "Firefox"], state="readonly")
    combo.pack(pady=5)
    combo.current(0)
    def confirmar():
        root.quit()
    btn = tk.Button(root, text="Aceptar", command=confirmar, bg="#4CAF50", fg="white")
    btn.pack(pady=20)
    root.mainloop()
    navegador = eleccion.get()
    try:
        root.destroy()
    except:
        pass
    return navegador

def preguntar_accion_despues_error():
    """Pregunta al usuario qué hacer después de un error con 3 opciones"""
    try:
        root = tk.Tk()
        root.title("Error en el Procesamiento")
        root.geometry("500x280")
        root.attributes('-topmost', True)
        
        resultado = tk.StringVar(value="reintentar")
        
        tk.Label(root, text="⚠️ Error en el procesamiento del radicado", 
                 font=("Arial", 12, "bold"), fg="red", pady=10).pack()
        tk.Label(root, text="Puede ser un problema temporal de red o el radicado no genera documento.\n¿Qué deseas hacer?", 
                 pady=10).pack()
        
        frame_botones = tk.Frame(root)
        frame_botones.pack(pady=15)
        
        def seleccionar_reintentar():
            resultado.set("reintentar")
            root.quit()
        
        def seleccionar_siguiente():
            resultado.set("siguiente")
            root.quit()
        
        def seleccionar_cerrar():
            resultado.set("cerrar")
            root.quit()
        
        # Botón 1: Reintentar mismo radicado
        btn_reintentar = tk.Button(frame_botones, text="🔄 Reintentar\nMismo Radicado", 
                                   command=seleccionar_reintentar, 
                                   bg="#4CAF50", fg="white", width=18, height=3,
                                   font=("Arial", 9, "bold"))
        btn_reintentar.pack(side=tk.TOP, pady=5)
        
        # Botón 2: Saltar al siguiente
        btn_siguiente = tk.Button(frame_botones, text="⏭️ Siguiente\nRadicado", 
                                  command=seleccionar_siguiente, 
                                  bg="#FF9800", fg="white", width=18, height=3,
                                  font=("Arial", 9, "bold"))
        btn_siguiente.pack(side=tk.TOP, pady=5)
        
        # Botón 3: Cerrar
        btn_cerrar = tk.Button(frame_botones, text="❌ Cerrar\nRobot", 
                              command=seleccionar_cerrar, 
                              bg="#f44336", fg="white", width=18, height=3,
                              font=("Arial", 9, "bold"))
        btn_cerrar.pack(side=tk.TOP, pady=5)
        
        root.mainloop()
        decision = resultado.get()
        
        try:
            root.destroy()
        except:
            pass  # Ignorar si ya fue destruida
        
        return decision
    except Exception as e:
        print(f"   ⚠️ Error al mostrar ventana de diálogo: {e}")
        print("   Usando entrada por consola...")
        print("\n   Opciones:")
        print("   1. Reintentar mismo radicado")
        print("   2. Siguiente radicado")
        print("   3. Cerrar robot")
        opcion = input("   Selecciona (1/2/3): ")
        if opcion == "2":
            return "siguiente"
        elif opcion == "3":
            return "cerrar"
        else:
            return "reintentar"

def preguntar_cargar_otro_dataset():
    """Pregunta si desea cargar otro dataset o cerrar el navegador"""
    try:
        root = tk.Tk()
        root.title("Proceso Completado")
        root.geometry("450x220")
        root.attributes('-topmost', True)
        
        resultado = tk.StringVar(value="cerrar")
        
        tk.Label(root, text="✅ Dataset Procesado Completamente", 
                 font=("Arial", 12, "bold"), fg="green", pady=10).pack()
        tk.Label(root, text="¿Qué deseas hacer ahora?", 
                 pady=10).pack()
        
        frame_botones = tk.Frame(root)
        frame_botones.pack(pady=15)
        
        def seleccionar_nuevo():
            resultado.set("nuevo")
            root.quit()
        
        def seleccionar_cerrar():
            resultado.set("cerrar")
            root.quit()
        
        # Botón 1: Cargar nuevo dataset
        btn_nuevo = tk.Button(frame_botones, text="📂 Cargar Otro\nDataset", 
                              command=seleccionar_nuevo, 
                              bg="#4CAF50", fg="white", width=18, height=3,
                              font=("Arial", 10, "bold"))
        btn_nuevo.pack(side=tk.LEFT, padx=10)
        
        # Botón 2: Cerrar navegador
        btn_cerrar = tk.Button(frame_botones, text="❌ Cerrar\nNavegador", 
                              command=seleccionar_cerrar, 
                              bg="#f44336", fg="white", width=18, height=3,
                              font=("Arial", 10, "bold"))
        btn_cerrar.pack(side=tk.LEFT, padx=10)
        
        root.mainloop()
        decision = resultado.get()
        
        try:
            root.destroy()
        except:
            pass  # Ignorar si ya fue destruida
        
        return decision
    except Exception as e:
        print(f"   ⚠️ Error al mostrar ventana: {e}")
        print("   Usando entrada por consola...")
        opcion = input("   ¿Cargar otro dataset? (s/n): ")
        return "nuevo" if opcion.lower() == 's' else "cerrar"

def esperar_descarga_con_reintentos(carpeta, radicado, timeout=60, max_reintentos=3):
    """Espera a que aparezca un archivo en la carpeta con reintentos"""
    for intento in range(1, max_reintentos + 1):
        if intento > 1:
            print(f"      🔄 Reintento {intento}/{max_reintentos} para radicado {radicado}")
        
        print(f"      ⏳ Esperando descarga (máximo {timeout}s)...")
        tiempo_inicio = time.time()
        
        while True:
            archivos = glob.glob(os.path.join(carpeta, "*"))
            archivos_completos = [f for f in archivos if not f.endswith('.crdownload') 
                                  and not f.endswith('.tmp') 
                                  and not f.endswith('.part')]
            
            if archivos_completos:
                archivo = max(archivos_completos, key=os.path.getctime)
                print(f"      ✅ Archivo descargado: {os.path.basename(archivo)}")
                return archivo, intento
            
            if time.time() - tiempo_inicio > timeout:
                if intento < max_reintentos:
                    print(f"      ⏱️ Timeout alcanzado ({timeout}s) - Reintentando...")
                    time.sleep(2)
                break
            
            time.sleep(1)
    
    print(f"      ❌ No se pudo descargar después de {max_reintentos} intentos")
    return None, max_reintentos

def verificar_chrome_debug_activo():
    """Verifica si Chrome está corriendo con debug en puerto 9222"""
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', 9222))
        sock.close()
        return result == 0
    except:
        return False

def iniciar_driver(navegador):
    print(f"\n🚀 Configurando driver para: {navegador}...")
    driver = None
    usando_sesion_existente = False
    if not os.path.exists(CARPETA_TEMP_DESCARGAS):
        os.makedirs(CARPETA_TEMP_DESCARGAS)
        print(f"   📁 Carpeta creada: {CARPETA_TEMP_DESCARGAS}")

    prefs = {
        "download.default_directory": CARPETA_TEMP_DESCARGAS,
        "download.prompt_for_download": False,
        "safebrowsing.enabled": False,
        "safebrowsing.disable_download_protection": True,
        "plugins.always_open_pdf_externally": True,
        "profile.default_content_setting_values.automatic_downloads": 1,
    }

    try:
        if navegador == "Chrome":
            options = ChromeOptions()
            options.add_experimental_option("prefs", prefs)
            options.add_argument('--disable-features=DownloadBubble,DownloadBubbleV2')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_argument('--safebrowsing-disable-download-protection')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            
            # VERIFICAR si el puerto 9222 está activo
            print("   🔍 Verificando si Chrome está en modo debug...")
            puerto_activo = verificar_chrome_debug_activo()
            
            if puerto_activo:
                print("   ✅ Puerto 9222 detectado - Chrome está en modo debug")
                print("   🔌 Intentando conectar a la sesión existente...")
            else:
                print("   ⚠️ Puerto 9222 no disponible - Chrome NO está en modo debug")
            
            # INTENTAR conectar a sesión DEBUG existente
            try:
                options_debug = ChromeOptions()
                options_debug.add_experimental_option("prefs", prefs)
                options_debug.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
                
                # Aplicar opciones de bypass
                for arg in ['--disable-features=DownloadBubble,DownloadBubbleV2',
                           '--safebrowsing-disable-download-protection',
                           '--disable-blink-features=AutomationControlled']:
                    options_debug.add_argument(arg)
                
                driver = webdriver.Chrome(options=options_debug)
                usando_sesion_existente = True
                
                # Obtener info de la sesión
                try:
                    url_actual = driver.current_url
                    print("   ✅ ¡CONEXIÓN EXITOSA!")
                    print("   ♻️ Usando tu sesión de Chrome existente")
                    print(f"   🌐 Pestaña actual: {url_actual[:60]}...")
                    print("   💡 El robot reutilizará esta ventana sin cerrarla")
                except:
                    print("   ✅ Conexión exitosa a Chrome existente")
                
            except Exception as e_debug:
                print(f"   ❌ No se pudo conectar al Chrome existente")
                
                if not puerto_activo:
                    print("\n" + "="*70)
                    print("💡 PARA REUTILIZAR TU CHROME ACTUAL:")
                    print("="*70)
                    print("Tienes 2 opciones:")
                    print()
                    print("OPCIÓN A - Habilitar debug en tu Chrome actual:")
                    print("   1. Ejecuta: HABILITAR_DEBUG_CHROME_ABIERTO.bat")
                    print("   2. Eso cerrará Chrome (guardando sesión) y lo reabrirá con debug")
                    print("   3. Tus pestañas se restaurarán automáticamente")
                    print("   4. Ejecuta este robot de nuevo")
                    print()
                    print("OPCIÓN B - Usar un segundo perfil de Chrome:")
                    print("   1. Mantén tu Chrome actual abierto")
                    print("   2. Deja que el robot abra otro Chrome")
                    print("   3. Haz login en ese segundo Chrome")
                    print("="*70)
                else:
                    print(f"\n   ⚠️ Error de conexión: {str(e_debug)[:100]}")
                    print("   💡 El puerto está abierto pero la conexión falló")
                    print("   Puede ser un problema de permisos o configuración")
                
                respuesta = input("\n¿Deseas que el robot abra una NUEVA ventana de Chrome? (s/n): ")
                if respuesta.lower() != 's':
                    print("   Proceso cancelado.")
                    print("\n   💡 Ejecuta HABILITAR_DEBUG_CHROME_ABIERTO.bat y vuelve a intentar")
                    return None, False
                
                print("\n   🌐 Abriendo NUEVA ventana de Chrome...")
                service = ChromeService(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=options)
                try:
                    driver.execute_cdp_cmd('Browser.setDownloadBehavior', 
                                          {'behavior': 'allow', 'downloadPath': CARPETA_TEMP_DESCARGAS})
                except:
                    pass
                print("   ✅ Chrome iniciado (nueva ventana)")
                print("   ⚠️ IMPORTANTE: Esta es una nueva sesión, deberás hacer login")

    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return None, False

    return driver, usando_sesion_existente

# ================= FUNCIONES DE NAVEGACIÓN =================

def obtener_todos_los_frames(driver):
    frame_paths = [[]]
    def explorar_frames(ruta_actual=[]):
        try:
            driver.switch_to.default_content()
            for indice in ruta_actual:
                frames = driver.find_elements(By.TAG_NAME, "frame") + driver.find_elements(By.TAG_NAME, "iframe")
                if indice < len(frames):
                    driver.switch_to.frame(frames[indice])
            frames = driver.find_elements(By.TAG_NAME, "frame") + driver.find_elements(By.TAG_NAME, "iframe")
            for i in range(len(frames)):
                nueva_ruta = ruta_actual + [i]
                frame_paths.append(nueva_ruta)
                explorar_frames(nueva_ruta)
        except:
            pass
    explorar_frames()
    return frame_paths

def navegar_a_frame(driver, ruta_frame):
    try:
        driver.switch_to.default_content()
        for indice in ruta_frame:
            frames = driver.find_elements(By.TAG_NAME, "frame") + driver.find_elements(By.TAG_NAME, "iframe")
            if indice < len(frames):
                driver.switch_to.frame(frames[indice])
            else:
                return False
        return True
    except:
        return False

def intentar_click_elemento(driver, elemento):
    metodos = [
        ("Click directo", lambda e: e.click()),
        ("JavaScript click", lambda e: driver.execute_script("arguments[0].click();", e)),
    ]
    for nombre_metodo, metodo in metodos:
        try:
            metodo(elemento)
            return True
        except:
            continue
    return False

def buscar_y_clickear_elemento(driver, selectores, nombre_paso, timeout=10):
    print(f"   🔍 {nombre_paso}")
    frame_paths = obtener_todos_los_frames(driver)
    for estrategia in selectores:
        for ruta_frame in frame_paths:
            if not navegar_a_frame(driver, ruta_frame):
                continue
            try:
                elementos = driver.find_elements(estrategia['tipo'], estrategia['selector'])
                for elem in elementos:
                    try:
                        if elem.is_displayed() and intentar_click_elemento(driver, elem):
                            driver.switch_to.default_content()
                            print(f"      ✅ ÉXITO")
                            return True
                    except:
                        continue
            except:
                continue
    driver.switch_to.default_content()
    print(f"      ❌ FALLÓ")
    return False

def ingresar_texto_campo(driver, selectores_campo, texto, nombre_campo):
    print(f"   ⌨️ Ingresando '{texto}' en {nombre_campo}")
    frame_paths = obtener_todos_los_frames(driver)
    
    for estrategia in selectores_campo:
        for ruta_frame in frame_paths:
            if not navegar_a_frame(driver, ruta_frame):
                continue
            try:
                elementos = driver.find_elements(estrategia['tipo'], estrategia['selector'])
                for elem in elementos:
                    try:
                        if not elem.is_displayed() or not elem.is_enabled():
                            continue
                        
                        try:
                            elem.clear()
                            elem.send_keys(texto)
                            time.sleep(0.5)
                            if elem.get_attribute('value') == texto:
                                print(f"      ✅ Texto ingresado correctamente")
                                driver.switch_to.default_content()
                                return True
                        except:
                            pass
                        
                        try:
                            driver.execute_script(f"arguments[0].value = '{texto}';", elem)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: true }));", elem)
                            driver.execute_script("arguments[0].dispatchEvent(new Event('change', { bubbles: true }));", elem)
                            time.sleep(0.5)
                            if elem.get_attribute('value') == texto:
                                print(f"      ✅ Texto ingresado (JavaScript)")
                                driver.switch_to.default_content()
                                return True
                        except:
                            pass
                    except:
                        continue
            except:
                continue
    
    driver.switch_to.default_content()
    print(f"      ❌ No se pudo ingresar el texto")
    return False

def ejecutar_secuencia_navegacion(driver, radicado, es_primer_radicado=False):
    """Ejecuta la secuencia completa de navegación"""
    
    print(f"\n{'='*70}")
    print(f"📋 PROCESANDO RADICADO: {radicado}")
    print(f"{'='*70}")
    
    if es_primer_radicado:
        print("   🔄 Navegando por el menú completo (primer radicado)...")
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_DENUNCIAS_FISCALIZACION, 
                                          "PASO 1: Denuncias de Fiscalización"):
            return False
        time.sleep(2)
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_MUISCA, 
                                          "PASO 2: DIAN-MUISCA"):
            return False
        time.sleep(2)
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_DENUNCIAS_FISCALIZACION_MUISCA, 
                                          "PASO 3: Denuncias de Fiscalización (MUISCA)"):
            return False
        time.sleep(2)
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_GENERACION_REPORTES, 
                                          "PASO 4: Generación de Reportes"):
            return False
        time.sleep(3)
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_DROPDOWN_REPORTES, 
                                          "PASO 5a: Abrir Dropdown"):
            return False
        time.sleep(1)
        
        if not buscar_y_clickear_elemento(driver, SELECTORES_OPCION_DROPDOWN_REPORTE, 
                                          "PASO 5b: Seleccionar Formato"):
            return False
        time.sleep(2)
    else:
        print("   🔄 Limpiando campo para nuevo radicado...")
        time.sleep(1)
    
    if not ingresar_texto_campo(driver, SELECTORES_CAMPO_RADICADO, radicado, "Campo Radicado"):
        return False
    time.sleep(1)
    
    if not buscar_y_clickear_elemento(driver, SELECTORES_BOTON_GENERAR_REPORTE, 
                                      "PASO 7: Generar Formato"):
        return False
    
    print(f"   ✅ SECUENCIA COMPLETADA\n")
    return True

def pausar_para_login(sesion_recuperada):
    if not sesion_recuperada:
        print("\n" + "="*70)
        print("⏸️  PAUSA PARA LOGIN MANUAL")
        print("="*70)
        print("📋 INSTRUCCIONES:")
        print("   1️⃣  Realiza el LOGIN en el navegador")
        print("   2️⃣  Espera a que cargue el menú principal")
        print("   3️⃣  Presiona ENTER aquí")
        print("="*70)
        input("\n⏎ Presiona ENTER cuando hayas completado el login...")
        print("\n✅ Retomando control...\n")
    else:
        print("\n♻️  SESIÓN RECUPERADA")
        input("\n⏎ Presiona ENTER para continuar...")
        print("\n✅ Iniciando proceso...\n")

# ================= INICIO DEL PROCESO RPA =================

def main():
    if not os.path.exists(CARPETA_TEMP_DESCARGAS):
        os.makedirs(CARPETA_TEMP_DESCARGAS)
    if not os.path.exists(CARPETA_SALIDA):
        os.makedirs(CARPETA_SALIDA)
    
    print("\n" + "="*70)
    print("🤖 ROBOT AUTOMATIZADO - DESCARGA DE FORMATOS")
    print("="*70 + "\n")
    
    # Variables para mantener entre datasets
    driver = None
    sesion_recuperada = False
    navegador_elegido = None
    continuar_procesando = True
    numero_dataset = 0
    
    try:
        # Bucle principal para procesar múltiples datasets
        while continuar_procesando:
            numero_dataset += 1
            
            if numero_dataset > 1:
                print("\n" + "="*70)
                print(f"📂 CARGANDO DATASET #{numero_dataset}")
                print("="*70 + "\n")
            
            # Seleccionar archivo
            archivo_entrada = seleccionar_archivo()
            if not archivo_entrada:
                print("❌ No se seleccionó archivo")
                if numero_dataset == 1:
                    input("Presiona ENTER para salir...")
                    return
                else:
                    print("   Volviendo al menú de opciones...")
                    break

            print(f"   ✅ Archivo: {os.path.basename(archivo_entrada)}\n")

            # Cargar dataset
            print("📊 Cargando datos del archivo...")
            if archivo_entrada.endswith('.xlsx'):
                df = pd.read_excel(archivo_entrada)
            else:
                df = pd.read_csv(archivo_entrada, sep='\t' if '\t' in open(archivo_entrada).read() else ',')

            if 'Responsable' not in df.columns or 'Radicado' not in df.columns:
                print("❌ El archivo debe contener las columnas 'Responsable' y 'Radicado'")
                if numero_dataset == 1:
                    input("Presiona ENTER para salir...")
                    return
                else:
                    continue

            print(f"   ✅ {len(df)} radicados encontrados en el dataset\n")

            # Análisis de archivos
            print("🔍 Analizando archivos ya descargados...")
            radicados_descargados = analizar_archivos_descargados(CARPETA_SALIDA, df)
            indices_pendientes, estadisticas = generar_reporte_analisis(df, radicados_descargados)
            
            if len(indices_pendientes) == 0:
                print("✅ ¡TODOS LOS RADICADOS DE ESTE DATASET YA ESTÁN DESCARGADOS!")
                print("   No hay nada pendiente por procesar.")
                
                if numero_dataset == 1:
                    # Si es el primer dataset y ya está todo, ofrecer cargar otro
                    decision = preguntar_cargar_otro_dataset()
                    if decision == "nuevo":
                        continue
                    else:
                        return
                else:
                    # Si es un dataset adicional, ofrecer cargar otro
                    decision = preguntar_cargar_otro_dataset()
                    if decision == "nuevo":
                        continue
                    else:
                        break
            
            # Preguntar si continuar
            print(f"💡 Se procesarán {len(indices_pendientes)} radicados pendientes.")
            if numero_dataset == 1:
                respuesta = input("¿Deseas continuar? (s/n): ")
                if respuesta.lower() != 's':
                    print("   Proceso cancelado por el usuario.")
                    return
            else:
                print("   Continuando con el procesamiento...")

            # Inicializar navegador solo la primera vez
            if driver is None:
                navegador_elegido = seleccionar_navegador_ui()
                print(f"   ✅ Navegador: {navegador_elegido}\n")
                
                driver, sesion_recuperada = iniciar_driver(navegador_elegido)
                if not driver: 
                    input("Presiona ENTER para salir...")
                    return
                
                if not sesion_recuperada:
                    driver.get(URL_WEB)
                
                pausar_para_login(sesion_recuperada)
            else:
                print(f"   ♻️ Usando navegador ya iniciado\n")

            # Reporte para este dataset
            reporte = {
                "procesados": [],
                "exitosos": [],
                "fallidos": [],
                "omitidos": [],
                "detalles": []
            }

            print("\n" + "="*70)
            print(f"📥 INICIANDO DESCARGAS - DATASET #{numero_dataset}")
            print(f"⚙️  Configuración: {REINTENTOS_DESCARGA} reintentos | {TIMEOUT_DESCARGA}s timeout")
            print("="*70 + "\n")

            primer_radicado_procesado = False
            total_pendientes = len(indices_pendientes)
            
            # Procesar radicados pendientes
            for contador, index in enumerate(indices_pendientes, 1):
                row = df.iloc[index]
                responsable = str(row['Responsable']).strip()
                radicado = str(row['Radicado']).strip()
                
                nombre_carpeta_safe = limpiar_nombre(responsable)
                ruta_carpeta_responsable = os.path.join(CARPETA_SALIDA, nombre_carpeta_safe)
                if not os.path.exists(ruta_carpeta_responsable):
                    os.makedirs(ruta_carpeta_responsable)
                
                print(f"\n{'='*70}")
                print(f"📄 [{contador}/{total_pendientes}] Radicado: {radicado}")
                print(f"👤 Responsable: {responsable}")
                print(f"📍 Posición en dataset: {index+1}/{len(df)}")
                print('='*70)

                reporte["procesados"].append(radicado)
                intento_procesamiento = 0
                procesamiento_exitoso = False

                while intento_procesamiento < REINTENTOS_PROCESAMIENTO and not procesamiento_exitoso:
                    intento_procesamiento += 1
                    
                    if intento_procesamiento > 1:
                        print(f"\n   🔄 Reintento de procesamiento {intento_procesamiento}/{REINTENTOS_PROCESAMIENTO}")
                        print(f"   ⏳ Esperando 3 segundos antes de reintentar...")
                        time.sleep(3)
                    
                    try:
                        # Limpiar temporales
                        for f in glob.glob(os.path.join(CARPETA_TEMP_DESCARGAS, "*")):
                            try: 
                                os.remove(f)
                            except: 
                                pass

                        try:
                            driver.switch_to.default_content()
                        except:
                            print("   ⚠️ Error al cambiar al contexto por defecto")
                        
                        if intento_procesamiento > 1:
                            print("   🔄 Reintento detectado - Ejecutando secuencia completa desde el inicio")
                            es_primer_radicado_reintento = True
                        else:
                            es_primer_radicado_reintento = not primer_radicado_procesado

                        if not ejecutar_secuencia_navegacion(driver, radicado, es_primer_radicado_reintento):
                            raise Exception("Error en la secuencia de navegación")
                        
                        if intento_procesamiento == 1:
                            primer_radicado_procesado = True

                        print(f"   ⬇️ Esperando descarga (con {REINTENTOS_DESCARGA} reintentos)...")
                        archivo_descargado, num_intentos = esperar_descarga_con_reintentos(
                            CARPETA_TEMP_DESCARGAS, 
                            radicado,
                            timeout=TIMEOUT_DESCARGA, 
                            max_reintentos=REINTENTOS_DESCARGA
                        )

                        if archivo_descargado:
                            nombre_original = os.path.basename(archivo_descargado)
                            nombre_sin_extension, extension = os.path.splitext(nombre_original)
                            nuevo_nombre = f"{nombre_sin_extension}_{radicado}{extension}"
                            ruta_destino = os.path.join(ruta_carpeta_responsable, nuevo_nombre)
                            
                            shutil.move(archivo_descargado, ruta_destino)
                            
                            mensaje_intentos = f" (intento {num_intentos}/{REINTENTOS_DESCARGA})" if num_intentos > 1 else ""
                            mensaje_procesamiento = f" [Procesamiento: {intento_procesamiento}/{REINTENTOS_PROCESAMIENTO}]" if intento_procesamiento > 1 else ""
                            print(f"   ✅ DESCARGA EXITOSA{mensaje_intentos}{mensaje_procesamiento}")
                            print(f"   📁 Guardado: {nuevo_nombre}")
                            
                            reporte["exitosos"].append(radicado)
                            procesamiento_exitoso = True
                            
                            guardar_progreso(reporte["procesados"], reporte["exitosos"], reporte["fallidos"])
                            primer_radicado_procesado = True
                        else:
                            raise Exception(f"⏱️ Timeout en descarga después de {REINTENTOS_DESCARGA} intentos")
                        
                        driver.switch_to.default_content()
                        
                        if procesamiento_exitoso and contador < total_pendientes:
                            print(f"\n   ⏳ Esperando {TIEMPO_ESPERA_ENTRE_RADICADOS}s antes del siguiente radicado...")
                            time.sleep(TIEMPO_ESPERA_ENTRE_RADICADOS)

                    except Exception as e:
                        error_msg = str(e)
                        print(f"   ❌ ERROR: {error_msg}")
                        
                        if intento_procesamiento < REINTENTOS_PROCESAMIENTO:
                            decision = preguntar_accion_despues_error()
                            
                            if decision == "cerrar":
                                print("\n   🛑 Usuario decidió cerrar el robot")
                                reporte["fallidos"].append(radicado)
                                reporte["detalles"].append(f"{radicado}: {error_msg} (usuario canceló en intento {intento_procesamiento}/{REINTENTOS_PROCESAMIENTO})")
                                guardar_progreso(reporte["procesados"], reporte["exitosos"], reporte["fallidos"])
                                raise Exception("Proceso cancelado por el usuario")
                            
                            elif decision == "siguiente":
                                print(f"\n   ⏭️ Usuario decidió saltar al siguiente radicado")
                                print(f"   ℹ️ Marcando radicado {radicado} como fallido y continuando...")
                                reporte["fallidos"].append(radicado)
                                reporte["detalles"].append(f"{radicado}: {error_msg} (usuario saltó al siguiente)")
                                guardar_progreso(reporte["procesados"], reporte["exitosos"], reporte["fallidos"])
                                break
                            
                            else:
                                print(f"\n   🔄 Usuario decidió reintentar el mismo radicado...")
                        else:
                            print(f"\n   ❌ Se agotaron los {REINTENTOS_PROCESAMIENTO} intentos para el radicado {radicado}")
                            reporte["fallidos"].append(radicado)
                            reporte["detalles"].append(f"{radicado}: {error_msg} (agotados {REINTENTOS_PROCESAMIENTO} intentos)")
                            guardar_progreso(reporte["procesados"], reporte["exitosos"], reporte["fallidos"])
                            driver.switch_to.default_content()

            # Reporte del dataset procesado
            print("\n" + "="*70)
            print(f"📊 REPORTE DATASET #{numero_dataset}")
            print("="*70)
            print(f"   📋 Total en dataset: {len(df)}")
            print(f"   ✅ Ya descargados antes: {estadisticas['ya_descargados']}")
            print(f"   🔄 Procesados en esta sesión: {len(reporte['procesados'])}")
            print(f"   ✅ Exitosos ahora: {len(reporte['exitosos'])}")
            print(f"   ❌ Fallidos: {len(reporte['fallidos'])}")
            
            total_completados = estadisticas['ya_descargados'] + len(reporte['exitosos'])
            porcentaje_total = (total_completados / len(df)) * 100
            print(f"\n   📈 PROGRESO DE ESTE DATASET: {total_completados}/{len(df)} ({porcentaje_total:.1f}%)")
            
            if reporte['detalles']:
                print(f"\n📋 Errores en esta sesión:")
                for detalle in reporte['detalles']:
                    print(f"   • {detalle}")
            
            print("="*70)
            
            # Preguntar si cargar otro dataset
            decision = preguntar_cargar_otro_dataset()
            if decision != "nuevo":
                continuar_procesando = False

    except Exception as e_global:
        print(f"\n❌ Error crítico: {e_global}")
        import traceback
        traceback.print_exc()

    finally:
        if driver:
            print("\n" + "="*70)
            print("🎯 FINALIZANDO ROBOT")
            print("="*70)
            input("\n⏎ Presiona ENTER para cerrar el navegador...")
            
            try:
                driver.quit()
                print("✅ Navegador cerrado")
            except:
                pass
        
        print("\n🎉 ¡Proceso completado!")

if __name__ == "__main__":
    main()
