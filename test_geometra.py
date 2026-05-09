# test_geometra.py

print("Iniciando prueba de Geometra Semántico...")

try:
    from sentence_transformers import SentenceTransformer
    print("Paso 1: Importado SentenceTransformer con éxito.")

    model_name = 'all-MiniLM-L6-v2'
    print(f"Paso 2: Intentando cargar el modelo '{model_name}'...")

    # Esta es la línea que probablemente está fallando
    model = SentenceTransformer(model_name)
    print("Paso 3: ¡Modelo cargado exitosamente!")

    texto_prueba = "Esto es una prueba."
    print(f"Paso 4: Intentando generar un embedding para: '{texto_prueba}'")
    
    embedding = model.encode(texto_prueba)
    print("Paso 5: ¡Embedding generado con éxito!")
    print(f"Dimensiones del embedding: {embedding.shape}")

except Exception as e:
    print("\n--- OCURRIÓ UN ERROR ---")
    import traceback
    traceback.print_exc()

print("\nPrueba finalizada.")