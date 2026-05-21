/**
 * main.js — Logika Hubungan Frontend dan Server API
 */

const API_BASE_URL = 'http://127.0.0.1:5000/api';

const startSelect = document.getElementById('start-node');
const goalSelect = document.getElementById('goal-node');
const constraintSelect = document.getElementById('constraint');
const findBtn = document.getElementById('find-path-btn');
const resultPanel = document.getElementById('result-panel');
const resultContent = document.getElementById('result-content');
const statusMessage = document.getElementById('status-message');

document.addEventListener('DOMContentLoaded', () => {
    initMap();
    fetchLocations();
    findBtn.addEventListener('click', handleFindPath);
});

async function fetchLocations() {
    try {
        const response = await fetch(`${API_BASE_URL}/locations`);
        if (!response.ok) throw new Error('Gagal memuat data dari server.');
        const data = await response.json();
        
        populateDropdowns(data.nodes);
        drawNodes(data.nodes);
        drawEdges(data.nodes, data.edges);
    } catch (error) {
        showStatus(error.message, 'error');
    }
}

function populateDropdowns(nodes) {
    startSelect.innerHTML = '<option value="" disabled selected>Pilih Titik Awal</option>';
    goalSelect.innerHTML = '<option value="" disabled selected>Pilih Titik Tujuan</option>';
    nodes.forEach(node => {
        const optionHTML = `<option value="${node.id}">${node.name}</option>`;
        startSelect.insertAdjacentHTML('beforeend', optionHTML);
        goalSelect.insertAdjacentHTML('beforeend', optionHTML);
    });
}

async function handleFindPath() {
    const startId = startSelect.value;
    const goalId = goalSelect.value;
    const constraint = constraintSelect.value;

    if (!startId || !goalId) {
        showStatus('Harap pilih lokasi awal dan tujuan.', 'error');
        return;
    }

    hideStatus();
    resultPanel.classList.add('hidden');
    findBtn.textContent = 'Mencari...';
    findBtn.disabled = true;

    try {
        const response = await fetch(`${API_BASE_URL}/find-path`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ start: startId, goal: goalId, constraint: constraint })
        });

        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'Kesalahan server.');

        if (result.found) {
            displayResult(result);
            // PANGGIL FUNGSI BARU UNTUK GEOMETRI BERBELOK MENGIKUTI JALAN
            await drawSnappedPath(result.path_coords, result.constraint_used);
        } else {
            showStatus(result.message, 'error');
            clearPath();
        }
    } catch (error) {
        showStatus(error.message, 'error');
        clearPath();
    } finally {
        findBtn.textContent = 'Cari Jalur';
        findBtn.disabled = false;
    }
}

function displayResult(result) {
    resultPanel.classList.remove('hidden');
    const pathItems = result.path.map((nodeName, index) => {
        if (index === 0) return `<li><b>${nodeName}</b> (Mulai)</li>`;
        if (index === result.path.length - 1) return `<li><b>${nodeName}</b> (Tujuan)</li>`;
        return `<li>${nodeName}</li>`;
    }).join('');

    resultContent.innerHTML = `
        <div class="result-item"><strong>Jarak Tempuh</strong>${result.distance} Meter</div>
        <div class="result-item"><strong>Estimasi Waktu</strong>${result.estimated_time}</div>
        <div class="result-item"><strong>Kondisi Aktif</strong>${result.constraint_used}</div>
        <div class="result-item"><strong>Rute yang Dilalui</strong>
            <div class="path-list"><ol>${pathItems}</ol></div>
        </div>
    `;
}

function showStatus(message, type) {
    statusMessage.textContent = message;
    statusMessage.className = 'status-message';
    if (type === 'error') statusMessage.classList.add('status-error');
    statusMessage.classList.remove('hidden');
}

function hideStatus() { statusMessage.classList.add('hidden'); }