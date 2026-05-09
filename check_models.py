import os
import google.generativeai as genai
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Intentar obtener la clave singular O la primera de la lista plural
api_key = os.getenv("GOOGLE_API_KEY")
api_keys_list = os.getenv("GOOGLE_API_KEYS")

# Si no hay singular pero hay plural, tomamos la primera
if not api_key and api_keys_list:
    # Tomamos la primera clave antes de la coma y quitamos comillas si las hay
    api_key = api_keys_list.split(',')[0].strip().replace('"', '').replace("'", "")

if not api_key:
    print("Error: No se encontró GOOGLE_API_KEY ni GOOGLE_API_KEYS en tu archivo .env")
else:
    try:
        # Configurar con la clave encontrada
        genai.configure(api_key=api_key)
        print(f"Conectado con éxito usando la clave que empieza por: {api_key[:5]}...")
        print("\nModelos disponibles para 'generateContent':\n")
        
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
                
    except Exception as e:
        print(f"Ocurrió un error al contactar la API de Google: {e}")