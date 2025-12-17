document.addEventListener('DOMContentLoaded', () => {
    loadFiles();
});

const statusIndicator = document.getElementById('status-indicator');
const logConsole = document.getElementById('log-console');
const startBtn = document.getElementById('start-btn');
const fileSelect = document.getElementById('file-select');

function log(message, type = 'info') {
    const line = document.createElement('div');
    line.className = `log-line ${type}`;
    const timestamp = new Date().toLocaleTimeString();
    line.textContent = `[${timestamp}] ${message}`;
    logConsole.appendChild(line);
    logConsole.scrollTop = logConsole.scrollHeight;
}

async function loadFiles() {
    try {
        const response = await fetch('/api/files');
        const files = await response.json();

        fileSelect.innerHTML = '';
        if (files.length === 0) {
            const option = document.createElement('option');
            option.text = "No se encontraron archivos CSV";
            fileSelect.add(option);
            startBtn.disabled = true;
            return;
        }

        files.forEach(file => {
            const option = document.createElement('option');
            option.value = file;
            option.text = file;
            fileSelect.add(option);
        });

        log(`Archivos cargados: ${files.length} encontrados.`);
    } catch (error) {
        log('Error cargando archivos: ' + error, 'error');
    }
}

async function startTraining() {
    const filename = fileSelect.value;
    if (!filename) {
        log('Por favor selecciona un archivo.', 'error');
        return;
    }

    startBtn.disabled = true;
    startBtn.textContent = "PROCESANDO...";
    statusIndicator.textContent = "EJECUTANDO";
    statusIndicator.style.borderColor = "#fff";

    document.getElementById('dashboard').classList.add('hidden');
    document.getElementById('results-section').classList.add('hidden');

    log(`Iniciando análisis para: ${filename}`);

    try {
        const response = await fetch('/api/start', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ filename })
        });

        const result = await response.json();

        if (result.success) {
            log('Proceso completado exitosamente.');
            updateStats(result.stats, result.global_stats);
            showPlan(result.plan, result.files.plan);

            // Show backend logs
            if (result.logs) {
                result.logs.forEach(l => log(`[SYS] ${l}`));
            }
        } else {
            log('Error en el proceso: ' + result.error, 'error');
        }

    } catch (error) {
        log('Error de comunicación: ' + error, 'error');
    } finally {
        startBtn.disabled = false;
        startBtn.textContent = "INICIAR ANÁLISIS";
        statusIndicator.textContent = "ESPERANDO";
        statusIndicator.style.borderColor = "#333";
    }
}

function updateStats(stats, globalStats) {
    const grid = document.getElementById('stats-grid');
    grid.innerHTML = '';
    document.getElementById('dashboard').classList.remove('hidden');

    // Update Global Progress
    if (globalStats) {
        const globalFill = document.getElementById('global-progress-fill');
        const globalValue = document.getElementById('global-progress-value');
        const pct = globalStats.completion_rate.toFixed(1);

        // Animate
        setTimeout(() => {
            globalFill.style.width = `${pct}%`;
        }, 100);
        globalValue.textContent = `${pct}%`;
    }

    for (const [category, data] of Object.entries(stats)) {
        const total = data.total;
        const perfect = data.perfectos || 0;
        const criticalPct = (data.criticos / total) * 100;

        const card = document.createElement('div');
        card.className = 'stat-card';
        card.innerHTML = `
            <div class="stat-header">
                <div class="stat-label">${category.toUpperCase()}</div>
                <div class="stat-perfect-badge" title="Escenarios al 100%">
                    ★ ${perfect}
                </div>
            </div>
            <div class="stat-value">${data.criticos} <span style="font-size: 0.8rem; color: #666">CRÍTICOS</span></div>
            <div class="stat-bar">
                <div class="stat-bar-fill" style="width: ${criticalPct}%"></div>
            </div>
            <div class="stat-footer">
                ${total} Escenarios Totales
            </div>
        `;
        grid.appendChild(card);
    }
}

function showPlan(plan, filepath) {
    const viewer = document.getElementById('plan-viewer');
    const section = document.getElementById('results-section');
    const pathSpan = document.getElementById('plan-path');

    section.classList.remove('hidden');
    pathSpan.textContent = filepath;

    let content = '';
    plan.forEach(day => {
        content += `DÍA ${day.dia} - ${day.categoria}\n`;
        content += '----------------------------------------\n';
        day.ejercicios.forEach((ex, idx) => {
            content += `${idx + 1}. ${ex.escenario} (${ex.progreso}%)\n`;
        });
        content += '\n';
    });

    viewer.textContent = content;
}
