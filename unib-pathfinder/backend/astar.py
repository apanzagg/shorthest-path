"""
astar.py — Implementasi Algoritma A* Search dengan Constraint
=============================================================
Modul ini berisi implementasi murni algoritma A* untuk mencari
jalur terpendek antar node pada graf kampus Universitas Bengkulu.

Constraint yang didukung:
  - none             : Tidak ada constraint (semua jalan bisa dilalui)
  - avoid_closed     : Hindari jalan yang ditutup
  - pedestrian_only  : Hanya jalur pejalan kaki
  - avoid_crowded    : Hindari jalan yang ramai
"""

import heapq
import math
import json
import os


# ─────────────────────────────────────────────
# 1. LOAD DATA
# ─────────────────────────────────────────────

def load_graph_data():
    """
    Memuat data node dan edge dari file locations.json.
    Mengembalikan dict nodes dan list edges.
    """
    data_path = os.path.join(os.path.dirname(__file__), "data", "locations.json")
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["nodes"], data["edges"]


# ─────────────────────────────────────────────
# 2. HEURISTIC FUNCTION
# ─────────────────────────────────────────────

def heuristic(node_a, node_b):
    """
    Menghitung jarak Euclidean (dalam meter) antara dua node
    berdasarkan koordinat latitude dan longitude.

    Menggunakan pendekatan Haversine yang disederhanakan:
      1 derajat lintang ≈ 111.320 km
      1 derajat bujur   ≈ 111.320 * cos(lat) km

    Parameter:
      node_a (dict): Node asal dengan atribut 'lat' dan 'lng'
      node_b (dict): Node tujuan dengan atribut 'lat' dan 'lng'

    Mengembalikan:
      float: Perkiraan jarak dalam meter
    """
    lat1, lng1 = math.radians(node_a["lat"]), math.radians(node_a["lng"])
    lat2, lng2 = math.radians(node_b["lat"]), math.radians(node_b["lng"])

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    # Faktor konversi derajat ke meter
    meter_per_deg_lat = 111320
    meter_per_deg_lng = 111320 * math.cos((lat1 + lat2) / 2)

    dy = math.degrees(dlat) * meter_per_deg_lat
    dx = math.degrees(dlng) * meter_per_deg_lng

    return math.sqrt(dx ** 2 + dy ** 2)


# ─────────────────────────────────────────────
# 3. BANGUN ADJACENCY LIST
# ─────────────────────────────────────────────

def build_adjacency(nodes, edges, constraint):
    """
    Membangun adjacency list (graf berbobot) dari data edge.
    Edge yang tidak memenuhi constraint akan diabaikan.

    Parameter:
      nodes      (list): Daftar semua node dari locations.json
      edges      (list): Daftar semua edge dari locations.json
      constraint (str) : Salah satu dari: 'none', 'avoid_closed',
                         'pedestrian_only', 'avoid_crowded'

    Mengembalikan:
      dict: {node_id: [(neighbor_id, distance, edge_info), ...]}
    """
    # Buat mapping id → data node untuk kemudahan akses
    node_map = {n["id"]: n for n in nodes}

    # Inisialisasi adjacency list kosong untuk setiap node
    adj = {n["id"]: [] for n in nodes}

    for edge in edges:
        src  = edge["from"]
        dst  = edge["to"]
        dist = edge["distance"]

        # ── Terapkan filter berdasarkan constraint ──────────────────
        if constraint == "avoid_closed":
            # Lewati edge yang ditandai ditutup
            if edge.get("closed", False):
                continue

        elif constraint == "pedestrian_only":
            # Lewati edge yang bukan jalur pejalan kaki
            if not edge.get("pedestrian_only", False):
                continue

        elif constraint == "avoid_crowded":
            # Lewati edge yang ditandai ramai
            if edge.get("crowded", False):
                continue

        # Constraint 'none': semua edge diizinkan (tidak ada filter)

        # Graf tidak berarah → tambahkan dua arah
        adj[src].append((dst, dist, edge))
        adj[dst].append((src, dist, edge))

    return adj, node_map


# ─────────────────────────────────────────────
# 4. ALGORITMA A* SEARCH
# ─────────────────────────────────────────────

def astar_search(start_id, goal_id, constraint="none"):
    """
    Menjalankan algoritma A* dari node start ke node goal
    dengan mempertimbangkan constraint yang dipilih pengguna.

    Algoritma A* menggunakan fungsi evaluasi:
      f(n) = g(n) + h(n)
      di mana:
        g(n) = biaya aktual dari start ke node n
        h(n) = estimasi biaya dari n ke goal (heuristic)

    Parameter:
      start_id   (str): ID node awal
      goal_id    (str): ID node tujuan
      constraint (str): Constraint yang dipilih

    Mengembalikan:
      dict berisi:
        - path      : list nama node yang dilalui
        - path_ids  : list ID node yang dilalui
        - distance  : total jarak dalam meter
        - found     : True jika jalur ditemukan, False jika tidak
        - message   : pesan informatif
    """
    # Muat data dari JSON
    nodes, edges = load_graph_data()

    # Bangun graf dengan constraint
    adj, node_map = build_adjacency(nodes, edges, constraint)

    # Validasi: pastikan node start dan goal ada di data
    if start_id not in node_map:
        return {"found": False, "message": f"Node awal '{start_id}' tidak ditemukan."}
    if goal_id not in node_map:
        return {"found": False, "message": f"Node tujuan '{goal_id}' tidak ditemukan."}

    # Jika start == goal, langsung kembalikan hasil
    if start_id == goal_id:
        node_name = node_map[start_id]["name"]
        return {
            "found": True,
            "path": [node_name],
            "path_ids": [start_id],
            "distance": 0,
            "message": "Lokasi awal dan tujuan sama."
        }

    goal_node  = node_map[goal_id]
    start_node = node_map[start_id]

    # ── Inisialisasi struktur data A* ────────────────────────────
    # Priority queue: (f_score, node_id)
    open_set = []
    heapq.heappush(open_set, (0, start_id))

    # Lacak node pendahulu untuk rekonstruksi jalur
    came_from = {}

    # g_score[n] = biaya aktual terbaik dari start ke n
    g_score = {n["id"]: float("inf") for n in nodes}
    g_score[start_id] = 0

    # f_score[n] = g(n) + h(n)
    f_score = {n["id"]: float("inf") for n in nodes}
    f_score[start_id] = heuristic(start_node, goal_node)

    # Set node yang sudah dieksplorasi
    closed_set = set()

    # ── Loop utama A* ────────────────────────────────────────────
    while open_set:
        # Ambil node dengan f_score terkecil
        _, current = heapq.heappop(open_set)

        # Jika node sudah diproses, lewati
        if current in closed_set:
            continue

        # ── Tujuan tercapai ──────────────────────────────────────
        if current == goal_id:
            path_ids = _reconstruct_path(came_from, current)
            path_names = [node_map[nid]["name"] for nid in path_ids]
            total_dist = round(g_score[goal_id], 2)

            return {
                "found": True,
                "path": path_names,
                "path_ids": path_ids,
                "distance": total_dist,
                "message": "Jalur berhasil ditemukan."
            }

        closed_set.add(current)

        # ── Eksplorasi tetangga ──────────────────────────────────
        for neighbor_id, edge_dist, edge_info in adj[current]:
            if neighbor_id in closed_set:
                continue

            # Hitung g_score sementara melalui node current
            tentative_g = g_score[current] + edge_dist

            if tentative_g < g_score[neighbor_id]:
                # Jalur lebih baik ditemukan → perbarui
                came_from[neighbor_id] = current
                g_score[neighbor_id]   = tentative_g
                h                      = heuristic(node_map[neighbor_id], goal_node)
                f_score[neighbor_id]   = tentative_g + h
                heapq.heappush(open_set, (f_score[neighbor_id], neighbor_id))

    # ── Jalur tidak ditemukan ────────────────────────────────────
    constraint_msg = {
        "avoid_closed"    : "Constraint 'Hindari jalan ditutup' aktif.",
        "pedestrian_only" : "Constraint 'Hanya jalur pejalan kaki' aktif.",
        "avoid_crowded"   : "Constraint 'Hindari jalan ramai' aktif.",
        "none"            : ""
    }.get(constraint, "")

    return {
        "found"  : False,
        "message": f"Tidak ada jalur yang tersedia antara lokasi tersebut. {constraint_msg}"
    }


# ─────────────────────────────────────────────
# 5. REKONSTRUKSI JALUR
# ─────────────────────────────────────────────

def _reconstruct_path(came_from, current):
    """
    Merekonstruksi jalur dari goal ke start menggunakan
    dictionary came_from yang dibangun selama pencarian A*.

    Parameter:
      came_from (dict): Mapping node → node pendahulunya
      current   (str) : ID node tujuan (goal)

    Mengembalikan:
      list: ID node dari start ke goal (urutan benar)
    """
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path


# ─────────────────────────────────────────────
# 6. KALKULASI ESTIMASI WAKTU
# ─────────────────────────────────────────────

def estimate_time(distance_meters, constraint):
    """
    Mengestimasi waktu tempuh berdasarkan total jarak dan constraint.

    Asumsi kecepatan:
      - pedestrian_only : 4 km/jam (hanya berjalan kaki)
      - Lainnya         : 20 km/jam (kendaraan kampus / sepeda motor)

    Parameter:
      distance_meters (float): Total jarak dalam meter
      constraint      (str)  : Constraint yang digunakan

    Mengembalikan:
      str: Estimasi waktu dalam format "X menit Y detik"
    """
    if constraint == "pedestrian_only":
        speed_kmh = 4.0   # Kecepatan jalan kaki
    else:
        speed_kmh = 20.0  # Kecepatan kendaraan kampus

    # Konversi: meter / (km/jam × 1000/3600) = detik
    speed_ms    = speed_kmh * 1000 / 3600
    seconds     = distance_meters / speed_ms
    minutes     = int(seconds // 60)
    secs_remain = int(seconds % 60)

    if minutes == 0:
        return f"{secs_remain} detik"
    elif secs_remain == 0:
        return f"{minutes} menit"
    else:
        return f"{minutes} menit {secs_remain} detik"


# ─────────────────────────────────────────────
# 7. FUNGSI UTAMA (untuk pengujian mandiri)
# ─────────────────────────────────────────────

if __name__ == "__main__":
    # Contoh pengujian langsung dari terminal
    test_cases = [
        ("gerbang_utama", "auditorium", "none"),
        ("gerbang_utama", "auditorium", "avoid_closed"),
        ("gerbang_utama", "auditorium", "pedestrian_only"),
        ("rektorat",      "masjid_kampus", "avoid_crowded"),
    ]

    for start, goal, c in test_cases:
        print(f"\n[TEST] {start} → {goal} | Constraint: {c}")
        result = astar_search(start, goal, c)
        if result["found"]:
            print(f"  Jalur   : {' → '.join(result['path'])}")
            print(f"  Jarak   : {result['distance']} meter")
            print(f"  Waktu   : {estimate_time(result['distance'], c)}")
        else:
            print(f"  Gagal   : {result['message']}")