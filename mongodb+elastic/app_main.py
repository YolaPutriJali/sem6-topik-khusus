from flask import Flask, request, jsonify
from pymongo import MongoClient
from elasticsearch import Elasticsearch

app = Flask(__name__)

# =====================================================================
# KONEKSI KE DOCKER DATABASE
# =====================================================================
try:
    # Terhubung ke MongoDB di Docker
    mongo_client = MongoClient('mongodb://localhost:27017/')
    db = mongo_client['tiket_kapal_db']
    tickets_collection = db['tickets']
    mongo_client.server_info() 
    print("✅ MongoDB di Docker Berhasil Terhubung!")
except Exception as e:
    print(f"❌ Gagal Terhubung ke MongoDB: {e}")

try:
    # Terhubung ke Elasticsearch di Docker
    es_client = Elasticsearch('http://localhost:9200')
    if es_client.ping():
        print("✅ Elasticsearch di Docker Berhasil Terhubung!")
except Exception as e:
    print(f"❌ Gagal Terhubung ke Elasticsearch: {e}")


# =====================================================================
# ENDPOINT 1: INPUT TIKET (Dual-Write ke MongoDB & Elasticsearch)
# =====================================================================
@app.route('/api/tickets', methods=['POST'])
def create_ticket_dual_write():
    try:
        data = request.json
        
        ticket_document = {
            "destination": data.get('destination'),       # Contoh: "Pulau Pagang"
            "shipName": data.get('shipName'),             # Contoh: "Sirandah Express"
            "price": data.get('price'),                   # Contoh: 150000
            "departureTime": data.get('departureTime'),   # Contoh: "08:00 WIB"
            "description": data.get('description')         
        }

        # 1. Simpan permanen ke MongoDB (Source of Truth)
        result = tickets_collection.insert_one(ticket_document)
        mongodb_id = str(result.inserted_id) 

        # 2. Sinkronisasi data ke Elasticsearch index memakai ID yang sama
        ticket_document['_id'] = mongodb_id
        es_client.index(
            index='tickets_idx',
            id=mongodb_id,
            document={
                "destination": ticket_document["destination"],
                "shipName": ticket_document["shipName"],
                "price": ticket_document["price"],
                "departureTime": ticket_document["departureTime"],
                "description": ticket_document["description"]
            }
        )

        return jsonify({
            "status": "success",
            "message": "Data tiket sukses disimpan di MongoDB dan disalin ke Elasticsearch!",
            "data": ticket_document
        }), 201
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =====================================================================
# ENDPOINT 2: CARI TIKET (Pencarian Cepat lewat Elasticsearch)
# =====================================================================
@app.route('/api/tickets/search', methods=['GET'])
def search_tickets():
    try:
        keyword = request.args.get('q') # Contoh: /api/tickets/search?q=sirandah
        if not keyword:
            return jsonify({"error": "Silakan masukkan parameter pencarian 'q'"}), 400

        # DSL Query Elasticsearch untuk Full-Text Multi Column & Fuzzy Search
        query_body = {
            "query": {
                "multi_match": {
                    "query": keyword,
                    "fields": ["destination", "shipName", "description"],
                    "fuzziness": "AUTO"
                }
            }
        }

        response = es_client.search(index='tickets_idx', body=query_body)
        hits = response['hits']['hits']
        
        parsed_results = []
        for hit in hits:
            source = hit['_source']
            source['id'] = hit['_id']
            parsed_results.append(source)

        return jsonify({
            "status": "success",
            "search_engine": "Elasticsearch Engine",
            "total_found": len(parsed_results),
            "results": parsed_results
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(port=5000, debug=True)