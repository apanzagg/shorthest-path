from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import os
from astar import astar_search, estimate_time, load_graph_data

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "..", "frontend")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.route("/api/locations", methods=["GET"])
def get_locations():
    try:
        nodes, edges = load_graph_data()
        return jsonify({"nodes": nodes, "edges": edges}), 200
    except Exception as e:
        return jsonify({"error": f"Gagal memuat data lokasi: {str(e)}"}), 500

@app.route("/api/find-path", methods=["POST"])
def find_path():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Body request kosong."}), 400

    start_id   = data.get("start", "").strip()
    goal_id    = data.get("goal", "").strip()
    constraint = data.get("constraint", "none").strip()

    if not start_id or not goal_id:
        return jsonify({"error": "Titik awal dan tujuan wajib diisi."}), 400

    # Jalankan Algoritma A* murni di backend
    result = astar_search(start_id, goal_id, constraint)

    if not result["found"]:
        return jsonify(result), 200

    nodes, _ = load_graph_data()
    node_map = {n["id"]: n for n in nodes}

    # Kirim daftar koordinat dasar simpul rute ke frontend
    path_coords = [[node_map[nid]["lat"], node_map[nid]["lng"]] for nid in result["path_ids"]]
    estimated_time = estimate_time(result["distance"], constraint)

    constraint_labels = {
        "none": "Tidak ada constraint",
        "avoid_closed": "Hindari jalan ditutup",
        "pedestrian_only": "Hanya jalur pejalan kaki",
        "avoid_crowded": "Hindari jalan ramai"
    }

    return jsonify({
        "found": True,
        "path": result["path"],
        "path_ids": result["path_ids"],
        "path_coords": path_coords,
        "distance": result["distance"],
        "estimated_time": estimated_time,
        "constraint_used": constraint_labels.get(constraint, constraint),
        "message": result["message"]
    }), 200

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)