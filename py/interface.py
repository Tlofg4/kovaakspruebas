from flask import Flask, render_template, jsonify, request
import os
import sys

# Add current directory to path to import processor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from procesador_entrenamiento import ejecutar_proceso, obtener_archivos_csv

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/files')
def get_files():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    base_dir = os.path.dirname(script_dir)
    csv_dir = os.path.join(base_dir, 'csv')
    files = obtener_archivos_csv(csv_dir)
    return jsonify(files)

@app.route('/api/start', methods=['POST'])
def start_process():
    data = request.json
    filename = data.get('filename')
    
    if not filename:
        return jsonify({'success': False, 'error': 'No filename provided'})
        
    result = ejecutar_proceso(filename)
    return jsonify(result)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
