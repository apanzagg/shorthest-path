/**
 * map.js — Modul Visualisasi Peta dengan OSRM Snapping Engine
 */

let map;
let pathLayer; 
let markersLayer;
let edgesLayer;

// Koordinat pusat Universitas Bengkulu (Kandang Limun)
const UNIB_CENTER = [-3.7610, 102.2730]; 

function initMap() {
    map = L.map('map').setView(UNIB_CENTER, 16);

    // Menggunakan peta CartoDB Voyager yang bersih dan modern
    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
        attribution: '&copy; OpenStreetMap &copy; CARTO',
        subdomains: 'abcd',
        maxZoom: 19
    }).addTo(map);

    markersLayer = L.layerGroup().addTo(map);
    edgesLayer = L.layerGroup().addTo(map);
    pathLayer = L.layerGroup().addTo(map);
}

function drawNodes(nodes) {
    markersLayer.clearLayers();
    nodes.forEach(node => {
        const marker = L.marker([node.lat, node.lng]).addTo(markersLayer);
        marker.bindPopup(`<b>${node.name}</b><br>${node.description}`);
    });
}

/**
 * Menggambar jalan penghubung dasar agar mengikuti jalan asli peta
 */
async function drawEdges(nodes, edges) {
    edgesLayer.clearLayers();
    const nodeMap = {};
    nodes.forEach(n => { nodeMap[n.id] = n; });

    // Batasi penggambaran jalan dasar agar tidak membebani performa browser
    for (let edge of edges) {
        const n1 = nodeMap[edge.from];
        const n2 = nodeMap[edge.to];
        if (!n1 || !n2) continue;

        let color = '#cbd5e1'; 
        let dashArray = null;

        if (edge.closed) { color = '#ef4444'; dashArray = '5, 5'; }
        else if (edge.pedestrian_only) { color = '#10b981'; dashArray = '2, 5'; }
        else if (edge.crowded) { color = '#f59e0b'; }

        // Gambar garis lurus tipis transparan sebagai indikator jaringan graf dasar
        L.polyline([[n1.lat, n1.lng], [n2.lat, n2.lng]], {
            color: color,
            weight: 2,
            opacity: 0.4,
            dashArray: dashArray
        }).addTo(edgesLayer);
    }
}

/**
 * Fungsi Inti: Mengambil kordinat belokan asli dari OpenStreetMap (OSRM API)
 * Berdasarkan urutan node hasil keputusan Algoritma A*
 */
async function drawSnappedPath(pathCoords, constraint) {
    pathLayer.clearLayers();
    if (!pathCoords || pathCoords.length === 0) return;

    // Tentukan profil rute OSRM (Jalan kaki vs Berkendara)
    const profile = (constraint === 'Hanya jalur pejalan kaki') ? 'foot' : 'driving';
    
    // Format kordinat menjadi string: lng,lat;lng,lat... sesuai dokumentasi OSRM
    const osrmCoords = pathCoords.map(coord => `${coord[1]},${coord[0]}`).join(';');
    const url = `https://router.project-osrm.org/route/v1/${profile}/${osrmCoords}?overview=full&geometries=geojson`;

    try {
        const response = await fetch(url);
        if (!response.ok) throw new Error("Gagal mengambil geometri jalan.");
        const data = await response.json();

        if (data.routes && data.routes.length > 0) {
            // GeoJSON mengembalikan [lng, lat], balikkan menjadi [lat, lng] untuk Leaflet
            const routeCoords = data.routes[0].geometry.coordinates.map(pt => [pt[1], pt[0]]);
            
            // Gambar rute melengkung tebal yang mengalir mulus di atas jalan peta
            const polyline = L.polyline(routeCoords, {
                color: '#2563eb',
                weight: 6,
                opacity: 0.9,
                lineCap: 'round',
                lineJoin: 'round'
            }).addTo(pathLayer);

            map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
        } else {
            // Fallback jika API OSRM sibuk
            const polyline = L.polyline(pathCoords, { color: '#2563eb', weight: 5 }).addTo(pathLayer);
            map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
        }
    } catch (e) {
        // Fallback jika offline / error
        const polyline = L.polyline(pathCoords, { color: '#2563eb', weight: 5 }).addTo(pathLayer);
        map.fitBounds(polyline.getBounds(), { padding: [50, 50] });
    }

    // Gambar Penanda Start & Goal
    L.circleMarker(pathCoords[0], { radius: 7, fillColor: "#10b981", color: "#fff", weight: 2, fillOpacity: 1 }).addTo(pathLayer);
    L.circleMarker(pathCoords[pathCoords.length - 1], { radius: 7, fillColor: "#ef4444", color: "#fff", weight: 2, fillOpacity: 1 }).addTo(pathLayer);
}

function clearPath() {
    pathLayer.clearLayers();
    map.setView(UNIB_CENTER, 16);
}