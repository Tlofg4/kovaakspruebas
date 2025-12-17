import pandas as pd
import json
from datetime import datetime
from collections import defaultdict

def procesar_benchmarks(file_path="csv/benchmarks.csv"):
    """Procesa el archivo CSV de benchmarks y extrae los datos estructurados"""
    print("Leyendo:", file_path)
    df = pd.read_csv(file_path, header=0)
    
    # Mapear columnas esperadas
    cols = df.columns.tolist()
    cat_col, sub_col, scen_col, prog_col = cols[0], cols[1], cols[2], cols[3]
    
    # Crear dataframe limpio
    df2 = df[[cat_col, sub_col, scen_col, prog_col]].copy()
    df2[cat_col] = df2[cat_col].ffill()
    df2[sub_col] = df2[sub_col].ffill()
    
    # Normalizar strings
    df2[scen_col] = df2[scen_col].astype(str).str.strip()
    df2[prog_col] = df2[prog_col].astype(str).str.strip()
    
    # Eliminar filas que parecen cabeceras o vacías
    mask_bad = (df2[scen_col].str.lower().isin(['scenario', '']) | 
                df2[scen_col].str.contains('Unnamed', na=False) |
                df2[scen_col].isna())
    df2_clean = df2[~mask_bad].copy()
    
    # Convertir progreso
    df2_clean[prog_col] = df2_clean[prog_col].str.replace('%', '', regex=False)
    df2_clean[prog_col] = pd.to_numeric(df2_clean[prog_col], errors='coerce')
    
    # Construir lista de escenarios
    escenarios = []
    for _, row in df2_clean.iterrows():
        cat = str(row[cat_col]).strip()
        sub = str(row[sub_col]).strip()
        scen = str(row[scen_col]).strip()
        prog = row[prog_col]
        
        if pd.isna(prog):
            continue
            
        escenarios.append({
            'categoria': cat,
            'subcategoria': sub,
            'escenario': scen,
            'progreso': prog
        })
    
    return escenarios

def clasificar_y_ordenar_escenarios(escenarios):
    """Clasifica escenarios por categoría y los ordena por prioridad (peor progreso primero)"""
    por_categoria = defaultdict(list)
    
    for escenario in escenarios:
        por_categoria[escenario['categoria']].append(escenario)
    
    # Ordenar cada categoría por progreso (peor primero)
    for categoria in por_categoria:
        por_categoria[categoria].sort(key=lambda x: x['progreso'])
    
    return dict(por_categoria)

def calcular_repeticiones(progreso):
    """Calcula repeticiones basado en el progreso"""
    if progreso <= 40:
        return 10  # Crítico
    elif progreso <= 70:
        return 6   # Medio
    else:
        return 3   # Bueno (mantenimiento)

def generar_rutina_diaria(escenarios_por_categoria, categoria, max_ejercicios=5):
    """Genera una rutina diaria sin duplicados y con repeticiones inteligentes"""
    if categoria not in escenarios_por_categoria:
        return None
    
    escenarios_cat = escenarios_por_categoria[categoria]
    
    # Separar por nivel de prioridad
    criticos = [e for e in escenarios_cat if e['progreso'] <= 40]
    medios = [e for e in escenarios_cat if 40 < e['progreso'] <= 70]
    buenos = [e for e in escenarios_cat if e['progreso'] > 70]
    
    rutina = []
    
    # Prioridad 1: Todos los críticos (hasta 3)
    for escenario in criticos[:3]:
        rutina.append({
            **escenario,
            'repeticiones': calcular_repeticiones(escenario['progreso'])
        })
    
    # Prioridad 2: Completar con medios
    espacios_restantes = max_ejercicios - len(rutina)
    for escenario in medios[:espacios_restantes]:
        rutina.append({
            **escenario,
            'repeticiones': calcular_repeticiones(escenario['progreso'])
        })
    
    # Prioridad 3: Solo si sobra espacio, agregar 1 bueno para confianza
    if len(rutina) < max_ejercicios and buenos:
        rutina.append({
            **buenos[0],
            'repeticiones': calcular_repeticiones(buenos[0]['progreso'])
        })
    
    return rutina

def generar_plan_semanal(escenarios_por_categoria, dias=6):
    """Genera un plan de 6 días con rotación inteligente"""
    categorias = list(escenarios_por_categoria.keys())
    
    if not categorias:
        return []
    
    # Calcular promedio de progreso por categoría para ordenar por prioridad
    promedios_categoria = {}
    for cat, escenarios in escenarios_por_categoria.items():
        promedio = sum(e['progreso'] for e in escenarios) / len(escenarios)
        promedios_categoria[cat] = promedio
    
    # Ordenar categorías por peor promedio primero
    categorias_ordenadas = sorted(categorias, key=lambda x: promedios_categoria[x])
    
    plan = []
    
    # Días 1-4: Una categoría por día
    for i in range(min(4, len(categorias_ordenadas))):
        rutina = generar_rutina_diaria(escenarios_por_categoria, categorias_ordenadas[i])
        if rutina:
            plan.append({
                'dia': i + 1,
                'categoria': categorias_ordenadas[i],
                'ejercicios': rutina
            })
    
    # Días 5-6: Repetir las 2 peores categorías
    if dias >= 5 and len(categorias_ordenadas) >= 1:
        rutina = generar_rutina_diaria(escenarios_por_categoria, categorias_ordenadas[0])
        if rutina:
            plan.append({
                'dia': 5,
                'categoria': f"{categorias_ordenadas[0]} (Refuerzo)",
                'ejercicios': rutina
            })
    
    if dias >= 6 and len(categorias_ordenadas) >= 2:
        rutina = generar_rutina_diaria(escenarios_por_categoria, categorias_ordenadas[1])
        if rutina:
            plan.append({
                'dia': 6,
                'categoria': f"{categorias_ordenadas[1]} (Refuerzo)",
                'ejercicios': rutina
            })
    
    return plan

def mostrar_plan_consola(plan):
    """Muestra el plan en consola de forma compacta"""
    print("\nPLAN DE ENTRENAMIENTO (6 DIAS)")
    print("=" * 50)
    
    for rutina in plan:
        print(f"\nDIA {rutina['dia']} - {rutina['categoria']}")
        print("-" * 30)
        
        for i, ejercicio in enumerate(rutina['ejercicios'], 1):
            prog = ejercicio['progreso']
            reps = ejercicio['repeticiones']
            nivel = "CRITICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
            print(f"{i}. {ejercicio['escenario'][:50]:<50} | {prog:3.0f}% | {reps:2d} reps | {nivel}")

def guardar_plan_texto(plan, archivo="txt/plan_entrenamiento_v2.txt"):
    """Guarda el plan en formato texto simple"""
    with open(archivo, "w", encoding="utf-8") as f:
        f.write("PLAN DE ENTRENAMIENTO PERSONALIZADO V2\n")
        f.write("=" * 50 + "\n")
        f.write(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("Formato: Sin duplicados, repeticiones inteligentes\n\n")
        
        for rutina in plan:
            f.write(f"DIA {rutina['dia']} - {rutina['categoria']}\n")
            f.write("-" * 40 + "\n")
            
            for i, ejercicio in enumerate(rutina['ejercicios'], 1):
                prog = ejercicio['progreso']
                reps = ejercicio['repeticiones']
                nivel = "CRITICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
                f.write(f"{i}. {ejercicio['escenario']}\n")
                f.write(f"   Subcategoria: {ejercicio['subcategoria']}\n")
                f.write(f"   Progreso: {prog}% ({nivel}) - {reps} repeticiones\n\n")
            
            f.write("\n")

def generar_html_interactivo(plan, archivo="txt/plan_entrenamiento_v2.html"):
    """Genera HTML con checkboxes interactivos"""
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Plan de Entrenamiento V2</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 20px; background: #f0f2f5; }}
        .container {{ max-width: 1000px; margin: 0 auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; text-align: center; margin-bottom: 30px; }}
        .dia {{ margin: 25px 0; padding: 20px; border: 2px solid #ecf0f1; border-radius: 10px; background: #fafbfc; }}
        .categoria {{ font-size: 1.3em; font-weight: bold; color: #34495e; margin-bottom: 15px; padding-bottom: 10px; border-bottom: 2px solid #3498db; }}
        .ejercicio {{ margin: 12px 0; padding: 15px; border-radius: 8px; background: white; border-left: 5px solid #95a5a6; display: flex; align-items: center; }}
        .ejercicio.critico {{ border-left-color: #e74c3c; }}
        .ejercicio.medio {{ border-left-color: #f39c12; }}
        .ejercicio.bueno {{ border-left-color: #27ae60; }}
        .checkbox {{ margin-right: 15px; transform: scale(1.2); }}
        .info {{ flex-grow: 1; }}
        .nombre {{ font-weight: bold; font-size: 1.1em; margin-bottom: 5px; }}
        .detalles {{ color: #7f8c8d; font-size: 0.9em; }}
        .reps {{ background: #3498db; color: white; padding: 5px 10px; border-radius: 15px; font-weight: bold; margin-left: 10px; }}
        .progreso {{ display: inline-block; width: 60px; text-align: center; }}
        .stats {{ background: #ecf0f1; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Plan de Entrenamiento Personalizado V2</h1>
        <div class="stats">
            <strong>Generado:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 
            <strong>Duracion:</strong> 6 dias | 
            <strong>Formato:</strong> Sin duplicados, repeticiones inteligentes
        </div>
"""
    
    for rutina in plan:
        html += f"""
        <div class="dia">
            <div class="categoria">DIA {rutina['dia']} - {rutina['categoria']}</div>
        """
        
        for i, ejercicio in enumerate(rutina['ejercicios'], 1):
            prog = ejercicio['progreso']
            reps = ejercicio['repeticiones']
            clase = "critico" if prog <= 40 else "medio" if prog <= 70 else "bueno"
            nivel = "CRITICO" if prog <= 40 else "MEDIO" if prog <= 70 else "BUENO"
            
            html += f"""
            <div class="ejercicio {clase}">
                <input type="checkbox" class="checkbox" id="dia{rutina['dia']}_ej{i}">
                <div class="info">
                    <div class="nombre">{i}. {ejercicio['escenario']}</div>
                    <div class="detalles">
                        {ejercicio['subcategoria']} | 
                        <span class="progreso">{prog}%</span> | 
                        {nivel}
                    </div>
                </div>
                <div class="reps">{reps} reps</div>
            </div>
            """
        
        html += "</div>"
    
    html += """
        </div>
        <script>
            // Guardar estado de checkboxes en localStorage
            document.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
                const id = checkbox.id;
                checkbox.checked = localStorage.getItem(id) === 'true';
                
                checkbox.addEventListener('change', function() {
                    localStorage.setItem(id, this.checked);
                });
            });
        </script>
    </body>
</html>
    """
    
    with open(archivo, "w", encoding="utf-8") as f:
        f.write(html)

def guardar_json(plan, archivo="txt/plan_entrenamiento_v2.json"):
    """Guarda el plan en formato JSON para reutilización"""
    data = {
        'generado': datetime.now().isoformat(),
        'version': '2.0',
        'descripcion': 'Plan sin duplicados con repeticiones inteligentes',
        'plan': plan
    }
    
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def main():
    """Función principal mejorada"""
    print("GENERADOR DE RUTINAS V2 - SIN DUPLICADOS")
    print("=" * 50)
    
    # Procesar datos
    escenarios = procesar_benchmarks()
    escenarios_por_categoria = clasificar_y_ordenar_escenarios(escenarios)
    
    # Mostrar estadísticas
    print(f"\nCategorias encontradas: {len(escenarios_por_categoria)}")
    for cat, escenarios_cat in escenarios_por_categoria.items():
        criticos = len([e for e in escenarios_cat if e['progreso'] <= 40])
        medios = len([e for e in escenarios_cat if 40 < e['progreso'] <= 70])
        buenos = len([e for e in escenarios_cat if e['progreso'] > 70])
        promedio = sum(e['progreso'] for e in escenarios_cat) / len(escenarios_cat)
        print(f"  {cat}: {len(escenarios_cat)} escenarios (Promedio: {promedio:.1f}%)")
        print(f"    Criticos: {criticos} | Medios: {medios} | Buenos: {buenos}")
    
    # Generar plan de 6 días
    plan = generar_plan_semanal(escenarios_por_categoria, dias=6)
    
    # Mostrar en consola
    mostrar_plan_consola(plan)
    
    # Guardar archivos
    guardar_plan_texto(plan)
    
    print(f"\nArchivo generado:")
    print(f"  - txt/plan_entrenamiento_v2.txt")
    
    # Resumen final
    total_ejercicios = sum(len(rutina['ejercicios']) for rutina in plan)
    total_reps = sum(sum(ej['repeticiones'] for ej in rutina['ejercicios']) for rutina in plan)
    
    print(f"\nResumen del plan:")
    print(f"  - {len(plan)} dias de entrenamiento")
    print(f"  - {total_ejercicios} ejercicios unicos (sin duplicados)")
    print(f"  - {total_reps} repeticiones totales")
    print(f"  - Dia 7: DESCANSO")

if __name__ == "__main__":
    main()