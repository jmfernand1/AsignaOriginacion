import pandas as pd
import requests
import json

BASE_URL = "http://127.0.0.1:5000/api/"
# Endpoints
API_AGENTES = BASE_URL + "agentes/"
API_TIPOS = BASE_URL + "tipos-caso/"
API_CASOS = BASE_URL + "casos/bulk_upsert/"

def cargar_agentes(csv_path):
   print("\n📌 Cargando agentes...")
   df = pd.read_csv(csv_path)
   for _, row in df.iterrows():
       payload = {
           "nombre": row["nombre"],
           "capacidad_diaria": int(row["capacidad_diaria"]),
           "casos_asignados_hoy": int(row["casos_asignados_hoy"]),
           "activo": bool(row["activo"]),
       }
       r = requests.post(API_AGENTES, json=payload)
       if r.status_code not in (200, 201):
           print("❌ Error cargando agente:", payload)
       else:
           print("✔️ Agente cargado:", row["nombre"])

def cargar_tipos_caso(csv_path):
   print("\n📌 Cargando tipos de caso...")
   df = pd.read_csv(csv_path)
   for _, row in df.iterrows():
       payload = {
           "nombre": row["nombre"],
           "prioridad_nivel": int(row["prioridad_nivel"])
       }
       r = requests.post(API_TIPOS, json=payload)
       if r.status_code not in (200, 201):
           print("❌ Error cargando tipo:", payload)
       else:
           print("✔️ Tipo de caso cargado:", row["nombre"])

def cargar_casos(csv_path):
   print("\n📌 Cargando casos...")
   df = pd.read_csv(csv_path)
   print(df, df.info())
   df['fecha_ingreso'] = pd.to_datetime(df['fecha_ingreso'], format='%d/%m/%Y').dt.strftime('%Y-%m-%d')
   # Importante: convertir tipo_caso de string → ID numérico del modelo TipoCaso
   # Primero obtener los tipos del servidor
   tipos_resp = requests.get(API_TIPOS).json()
   tipos_map = {t["nombre"]: t["id"] for t in tipos_resp}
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
   r = requests.post(API_CASOS, json=registros)
   print("📥 Respuesta del servidor:")
   print(r.status_code, r.json())

if __name__ == "__main__":
   print("🚀 Iniciando ETL...")
   #cargar_agentes("agentes_dummy.csv")
   #cargar_tipos_caso("tipos_dummy.csv")
   cargar_casos("casos_dummy.csv")
   print("\n🎉 ETL finalizada exitosamente.")