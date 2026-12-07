import chromadb

from app.config import CHROMA_PATH


client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name="demo_sop"
)

collection.upsert(
    ids=["demo_001", "demo_002", "demo_003"],
    documents=[
        "Contoh SOP penyimpanan ayam: ayam mentah disimpan di freezer.",
        "Contoh SOP pencatatan stok: persediaan dicatat setiap hari.",
        "Contoh SOP kebersihan: area dapur dibersihkan setelah digunakan.",
    ],
    metadatas=[
        {"source": "dummy", "topic": "penyimpanan"},
        {"source": "dummy", "topic": "stok"},
        {"source": "dummy", "topic": "kebersihan"},
    ],
)

print("Jumlah dokumen:", collection.count())

results = collection.query(
    query_texts=["Di mana ayam mentah disimpan?"],
    n_results=1,
)

print("Pertanyaan: Di mana ayam mentah disimpan?")
print("Dokumen ditemukan:", results["documents"][0])
print("Metadata:", results["metadatas"][0])