import pandas as pd
import requests
import json

BASE_URL = "http://127.0.0.1:8000/api/"
# Endpoints
API_AGENTES = BASE_URL + "agentes/"
API_TIPOS = BASE_URL + "tipos-caso/"
API_CASOS = BASE_URL + "casos/bulk_upsert/"

def cargar_agentes(csv_path):
   print("\n📌 Cargando agentes...")
   df = pd.read_csv(csv_path, sep=",")
   print(df, df.info())
   for _, row in df.iterrows():
       payload = {
           "nombre": row["nombre"],
           "capacidad_diaria": int(row["capacidad_diaria"]),
           "casos_asignados_hoy": int(row["casos_asignados_hoy"]),
           "activo": bool(row["activo"]),
       }
       try:
           r = requests.post(API_AGENTES, json=payload)
           if r.status_code not in (200, 201):
               print(f"❌ Error cargando agente: {payload['nombre']}")
               print(f"   Status: {r.status_code}, Respuesta: {r.text[:200]}")
           else:
               print("✔️ Agente cargado:", row["nombre"])
       except requests.exceptions.RequestException as e:
           print(f"❌ Error de conexión al cargar agente {payload['nombre']}: {e}")

def cargar_tipos_caso(csv_path):
   print("\n📌 Cargando tipos de caso...")
   df = pd.read_csv(csv_path, sep=",")
   print(df, df.info())
   for _, row in df.iterrows():
       payload = {
           "nombre": row["nombre"],
           "prioridad_nivel": int(row["prioridad_nivel"])
       }
       try:
           r = requests.post(API_TIPOS, json=payload)
           if r.status_code not in (200, 201):
               print(f"❌ Error cargando tipo: {payload['nombre']}")
               print(f"   Status: {r.status_code}, Respuesta: {r.text[:200]}")
           else:
               print("✔️ Tipo de caso cargado:", row["nombre"])
       except requests.exceptions.RequestException as e:
           print(f"❌ Error de conexión al cargar tipo {payload['nombre']}: {e}")

def cargar_casos(csv_path):
   print("\n📌 Cargando casos...")
   df = pd.read_csv(csv_path, sep=",")
   print(df, df.info())
   df['fecha_ingreso'] = pd.to_datetime(df['fecha_ingreso'], format='%d/%m/%Y').dt.strftime('%Y-%m-%d')
   # Importante: convertir tipo_caso de string → ID numérico del modelo TipoCaso
   # Primero obtener los tipos del servidor
   print("🔄 Obteniendo tipos de caso del servidor...")
   try:
       tipos_r = requests.get(API_TIPOS)
       if tipos_r.status_code != 200:
           print(f"❌ Error obteniendo tipos de caso: Status {tipos_r.status_code}")
           print(f"   Respuesta: {tipos_r.text[:200]}")
           return
       try:
           tipos_resp = tipos_r.json()
       except requests.exceptions.JSONDecodeError as e:
           print(f"❌ Error parseando JSON de tipos de caso: {e}")
           print(f"   Respuesta recibida: {tipos_r.text[:200]}")
           return
   except requests.exceptions.RequestException as e:
       print(f"❌ Error de conexión al obtener tipos de caso: {e}")
       return
   
   tipos_map = {t["nombre"]: t["id"] for t in tipos_resp}
   print(f"✔️ Tipos de caso obtenidos: {len(tipos_map)} tipos")
   
   # Convertimos el DataFrame a JSON listo para la API
   registros = []
   for _, row in df.iterrows():
       registros.append({
           "id_caso": row["id_caso"],
           "fecha_ingreso": row["fecha_ingreso"],
           "hora_ingreso": row["hora_ingreso"],
           "tipo_caso": tipos_map.get(row["tipo_caso"], None),
           "poliza": row["poliza"] if pd.notna(row["poliza"]) else None,
           "estado": row["estado"]
       })
   print("🔄 Enviando casos a la API...")
   try:
       r = requests.post(API_CASOS, json=registros)
       print("📥 Respuesta del servidor:")
       print(f"   Status Code: {r.status_code}")
       if r.status_code in (200, 201):
           try:
               print(f"   Respuesta JSON: {r.json()}")
           except requests.exceptions.JSONDecodeError as e:
               print(f"   ⚠️ No se pudo parsear la respuesta como JSON: {e}")
               print(f"   Respuesta recibida: {r.text[:200]}")
       else:
           print(f"   ❌ Error en la respuesta: {r.text[:200]}")
   except requests.exceptions.RequestException as e:
       print(f"❌ Error de conexión al enviar casos: {e}")

if __name__ == "__main__":
   print("🚀 Iniciando ETL...")
   cargar_agentes("agentes_dummy.csv")
   cargar_tipos_caso("tipos_dummy.csv")
   cargar_casos("casos_dummy.csv")
   print("\n🎉 ETL finalizada exitosamente.")