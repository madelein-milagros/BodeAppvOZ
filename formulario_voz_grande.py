import sounddevice as sd
import vosk
import sys
import json
import time as tiempo_mod
import numpy as np
from difflib import get_close_matches

# ─────────────────────────────────────────
# BASE DE DATOS LOCAL (MOCK - Después se reemplaza con GLPI API)
# ─────────────────────────────────────────
GLPI_DATA = {
    "marcas": [
        "Dell", "HP", "Lenovo", "Apple", "Samsung", "Logitech", 
        "Microsoft", "Asus", "Acer", "Sony", "LG", "Huawei",
        "Xiaomi", "Motorola", "Canon", "Epson", "Brother"
    ],
    "estados": [
        "Nuevo", "Usado", "Malogrado", "Mantenimiento", 
        "De baja", "No encontrado", "En reparación"
    ],
    "tipos": [
        "Mouse", "Teclado", "Monitor", "Laptop", "Desktop", 
        "Impresora", "Scanner", "Proyector", "Disco duro", 
        "Memoria RAM", "Tarjeta de red", "Cable", "Adaptador"
    ],
    "ubicaciones": [
        "LAB-703", "LAB-701", "LAB-702", "AULA-101", "AULA-102",
        "OFICINA-1", "OFICINA-2", "ALMACEN", "SALA-SERVER"
    ],
    "modelos_comunes": [
        "MS116t1", "B100", "K120", "M100", "OptiPlex 3080",
        "Latitude 5420", "ThinkPad T14", "ProBook 450",
        "Inspiron 15", "Galaxy A03", "iPhone 13"
    ]
}

# ─────────────────────────────────────────
# CONFIGURACIÓN
# ─────────────────────────────────────────
SAMPLE_RATE = 16000
MODEL_PATH = "modelo_es_grande"
DEVICE_INDEX = 6  # ← Tu micrófono (FrontMic)

CAMPOS = [
    {"id": "marca", "pregunta": "¿Marca o fabricante?", "lista": "marcas"},
    {"id": "modelo", "pregunta": "¿Modelo?", "lista": "modelos_comunes"},
    {"id": "tipo", "pregunta": "¿Tipo de dispositivo?", "lista": "tipos"},
    {"id": "serial", "pregunta": "¿Número de serial?", "lista": None},  # Sin lista, texto libre
    {"id": "ubicacion", "pregunta": "¿Ubicación?", "lista": "ubicaciones"},
    {"id": "estado", "pregunta": "¿Estado?", "lista": "estados"},
]

print("🔵 Cargando modelo de Vosk...")
model = vosk.Model(MODEL_PATH)
print("✅ Modelo cargado.\n")

print("📋 FORMULARIO INTELIGENTE CON BÚSQUEDA")
print("======================================")
print("El sistema buscará coincidencias mientras hablas.\n")

# ─────────────────────────────────────────
# BUSCAR COINCIDENCIAS EN LA LISTA
# ─────────────────────────────────────────
def buscar_coincidencia(texto, nombre_lista):
    """Busca la mejor coincidencia en la lista"""
    if not nombre_lista or nombre_lista not in GLPI_DATA:
        return None, texto
    
    lista = GLPI_DATA[nombre_lista]
    texto_lower = texto.lower().strip()
    
    # Búsqueda exacta
    for item in lista:
        if item.lower() == texto_lower:
            return item, item
    
    # Búsqueda aproximada (fuzzy)
    coincidencias = get_close_matches(texto_lower, [x.lower() for x in lista], n=3, cutoff=0.6)
    
    if coincidencias:
        # Encontrar el valor original
        for original in lista:
            if original.lower() == coincidencias[0]:
                return original, f"{original} (coincidencia)"
    
    return None, texto

# ─────────────────────────────────────────
# MOSTRAR OPCIONES DISPONIBLES
# ─────────────────────────────────────────
def mostrar_opciones(nombre_lista):
    """Muestra las opciones disponibles"""
    if not nombre_lista or nombre_lista not in GLPI_DATA:
        return
    
    print(f"\n📋 Opciones disponibles:")
    opciones = GLPI_DATA[nombre_lista]
    for i, op in enumerate(opciones[:10], 1):  # Mostrar máx 10
        print(f"   {i}. {op}")
    if len(opciones) > 10:
        print(f"   ... y {len(opciones) - 10} más")

# ─────────────────────────────────────────
# ESCUCHAR CON SUGERENCIAS
# ─────────────────────────────────────────
def escuchar_con_sugerencias(pregunta, nombre_lista):
    """Escucha y muestra sugerencias en tiempo real"""
    print(f"\n🤖 {pregunta}")
    
    if nombre_lista:
        mostrar_opciones(nombre_lista)
    
    print("🎤 Di el valor (o 'ver lista' para ver todas las opciones)")
    print("   Espera 2 segundos en silencio para confirmar\n")
    
    recognizer = vosk.KaldiRecognizer(model, SAMPLE_RATE)
    respuesta = ""
    silencio_inicio = tiempo_mod.time()
    detectando = False
    ultima_sugerencia = ""
    
    def callback(indata, frames, time_info, status):
        nonlocal respuesta, silencio_inicio, detectando, ultima_sugerencia
        
        if status:
            print(status, file=sys.stderr)
        
        try:
            audio_array = np.frombuffer(bytes(indata), dtype=np.int16)
        except:
            audio_array = np.frombuffer(indata, dtype=np.int16)
        
        volumen = np.abs(audio_array).mean()
        
        if volumen > 100:
            detectando = True
            silencio_inicio = tiempo_mod.time()
        
        try:
            audio_bytes = bytes(indata)
        except:
            audio_bytes = indata.tobytes()
        
        if recognizer.AcceptWaveform(audio_bytes):
            resultado = json.loads(recognizer.Result())
            texto = resultado.get('text', '')
            
            if texto:
                # Comando especial: ver lista
                if 'ver lista' in texto.lower() or 'mostrar' in texto.lower():
                    if nombre_lista:
                        print(f"\n📋 TODAS LAS OPCIONES:")
                        for op in GLPI_DATA[nombre_lista]:
                            print(f"   • {op}")
                        print()
                    return
                
                # Buscar coincidencia
                if nombre_lista:
                    valor_encontrado, valor_mostrar = buscar_coincidencia(texto, nombre_lista)
                    
                    if valor_encontrado:
                        respuesta = valor_encontrado
                        print(f"\n✅ COINCIDENCIA ENCONTRADA:")
                        print(f"   🗣️ Dijiste: '{texto}'")
                        print(f"   ✅ Seleccionado: '{valor_encontrado}'")
                        print(f"   💾 Guardado: {valor_encontrado}\n")
                    else:
                        respuesta = texto
                        print(f"⚠️ Sin coincidencia exacta: '{texto}'")
                        print(f"   💾 Se usará: '{texto}' (se agregará a GLPI)\n")
                else:
                    # Campo sin lista (texto libre como serial)
                    respuesta = texto
                    print(f"✅ Capturado: '{texto}'\n")
    
    try:
        with sd.RawInputStream(samplerate=SAMPLE_RATE,
                               blocksize=8000,
                               dtype='int16',
                               channels=1,
                               callback=callback,
                               device=DEVICE_INDEX):
            
            tiempo_inicio = tiempo_mod.time()
            
            while True:
                sd.sleep(100)
                
                if detectando and (tiempo_mod.time() - silencio_inicio) > 2:
                    print("⏱️ Tiempo de espera terminado.")
                    break
                
                if (tiempo_mod.time() - tiempo_inicio) > 20:
                    print("⏱️ Tiempo máximo alcanzado.")
                    break
                    
    except Exception as e:
        print(f"❌ Error: {e}")
        return None
    
    return respuesta.strip() if respuesta.strip() else None

# ─────────────────────────────────────────
# FORMULARIO PRINCIPAL
# ─────────────────────────────────────────
datos = {}

try:
    for campo in CAMPOS:
        respuesta = escuchar_con_sugerencias(
            campo["pregunta"], 
            campo.get("lista")
        )
        
        if respuesta:
            datos[campo["id"]] = respuesta
            print(f"💾 {campo['id'].upper()} = {respuesta}")
        else:
            print(f"⚠️ Sin respuesta para {campo['id']}")
        
        tiempo_mod.sleep(0.5)
    
    # ─────────────────────────────────────────
    # RESULTADO FINAL
    # ─────────────────────────────────────────
    print("\n" + "="*60)
    print("✅ FORMULARIO COMPLETADO")
    print("="*60)
    print(json.dumps(datos, indent=2, ensure_ascii=False))
    print("="*60)
    
    # Guardar
    with open("inventario_glpi.json", "w", encoding="utf-8") as f:
        json.dump(datos, f, indent=2, ensure_ascii=False)
    
    print("💾 Datos guardados en 'inventario_glpi.json'")
    print("\n📝 LISTO PARA ENVIAR A GLPI:")
    print("   Cuando tengan la API, solo reemplazar GLPI_DATA")
    print("   con llamadas a la API real.\n")
    
except KeyboardInterrupt:
    print("\n\n🛑 Formulario cancelado.")
    if datos:
        print(json.dumps(datos, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"\n❌ Error: {e}")