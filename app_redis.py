from flask import Flask, request, jsonify
import redis

app = Flask(__name__)

try:
    redis_client = redis.Redis(
        host='localhost', 
        port=6379, 
        decode_responses=True 
    )
    redis_client.ping()
    print("Koneksi Redis Berhasil!")
except redis.ConnectionError as e:
    print(f"Koneksi Redis Gagal: {e}")

# =====================================================================
# ENDPOINT 1: SET (Menyimpan tiket sementara / Caching dengan Expire Time)
# =====================================================================
@app.route('/api/cache/ticket', methods=['POST'])
def set_ticket_cache():
    try:
        data = request.json
        ticket_id = data.get('ticket_id')
        details = data.get('details') 
        expire_time = data.get('expire', 60) 
        
        if not ticket_id or not details:
            return jsonify({"error": "ticket_id dan details harus diisi"}), 400
            
        redis_key = f"ticket:cache:{ticket_id}"
        
        redis_client.setex(redis_key, expire_time, details)
        
        return jsonify({
            "status": "success",
            "message": f"Data tiket '{ticket_id}' berhasil disimpan di Redis Cache!",
            "key_saved": redis_key,
            "expires_in": f"{expire_time} detik"
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# =====================================================================
# ENDPOINT 2: GET (Mengambil detail tiket dari cache)
# =====================================================================
@app.route('/api/cache/ticket/<ticket_id>', methods=['GET'])
def get_ticket_cache(ticket_id):
    try:
        redis_key = f"ticket:cache:{ticket_id}"
        
        cached_value = redis_client.get(redis_key)
        
        if cached_value is None:
            return jsonify({
                "status": "cache_miss",
                "message": f"Data tiket dengan ID '{ticket_id}' tidak ditemukan di cache (mungkin sudah expired/nil)"
            }), 404
            
        return jsonify({
            "status": "cache_hit",
            "ticket_id": ticket_id,
            "data": cached_value
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# =====================================================================
# ENDPOINT 3: DELETE (Menghapus tiket dari cache secara manual)
# =====================================================================
@app.route('/api/cache/ticket/<ticket_id>', methods=['DELETE'])
def delete_ticket_cache(ticket_id):
    try:
        redis_key = f"ticket:cache:{ticket_id}"
        
        result = redis_client.delete(redis_key)
        
        if result == 0:
            return jsonify({
                "status": "failed",
                "message": f"Key '{redis_key}' tidak ditemukan, gagal dihapus."
            }), 404
            
        return jsonify({
            "status": "success",
            "message": f"Data cache untuk tiket ID '{ticket_id}' berhasil dihapus secara manual!"
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(port=5001, debug=True)