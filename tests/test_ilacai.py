import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database import init_db
from backend.main import app
from backend.services.ollama_service import ollama_service
from backend.services.rag_service import rag_service
from fastapi.testclient import TestClient

init_db()
client = TestClient(app)


def test_root_status():
    """Verify health endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "prospektus_count" in data
    assert data["prospektus_count"] > 0
    print("[PASS] test_root_status")


def test_medication_crud_and_daily_doses():
    """Verify medication creation, schedule listing, and 'aldım' action."""
    # 1. Create a test medication
    new_med = {
        "name": "Glifor Test",
        "dosage": "1000 mg",
        "category": "Diyabet",
        "instructions": "Tok karnına",
        "times": "08:30, 20:30",
        "notes": "Yemekle birlikte alınmalı"
    }
    create_resp = client.post("/api/medications", json=new_med)
    assert create_resp.status_code == 201
    created_data = create_resp.json()
    med_id = created_data["id"]
    assert created_data["name"] == "Glifor Test"
    print(f"[PASS] test_medication_create: id={med_id}")

    # 2. Get list of medications
    list_resp = client.get("/api/medications")
    assert list_resp.status_code == 200
    meds = list_resp.json()
    assert any(m["id"] == med_id for m in meds)
    print(f"[PASS] test_medication_list: found {len(meds)} medications")

    # 3. Get today's doses
    doses_resp = client.get("/api/doses/today")
    assert doses_resp.status_code == 200
    doses = doses_resp.json()
    assert len(doses) >= 2
    test_doses = [d for d in doses if d["medication_id"] == med_id]
    assert len(test_doses) == 2
    dose_to_take = test_doses[0]
    assert dose_to_take["status"] == "BEKLIYOR"
    print(f"[PASS] test_doses_today: created {len(doses)} doses for today")

    # 4. Take the dose ("İlacımı Aldım")
    take_resp = client.post(f"/api/doses/{dose_to_take['dose_id']}/take")
    assert take_resp.status_code == 200
    take_data = take_resp.json()
    assert take_data["status"] == "ALINDI"
    assert "alındı" in take_data["message"].lower()
    print(f"[PASS] test_take_dose: dose_id={dose_to_take['dose_id']} marked as ALINDI")

    # 5. Verify status updated in today's list
    doses_resp2 = client.get("/api/doses/today")
    updated_doses = doses_resp2.json()
    taken_dose = next(d for d in updated_doses if d["dose_id"] == dose_to_take["dose_id"])
    assert taken_dose["status"] == "ALINDI"
    assert taken_dose["taken_at"] is not None
    print("[PASS] test_verify_taken_status")

    # 6. Undo dose
    undo_resp = client.post(f"/api/doses/{dose_to_take['dose_id']}/undo")
    assert undo_resp.status_code == 200
    print("[PASS] test_undo_dose")

    # 7. Delete test medication
    del_resp = client.delete(f"/api/medications/{med_id}")
    assert del_resp.status_code == 200
    print(f"[PASS] test_medication_delete: id={med_id}")


def test_rag_service():
    """Verify prospectus indexing and search retrieval."""
    assert len(rag_service.chunks) > 0

    # Search for Parol usage
    chunks = rag_service.search("Parol aç mı tok mu içilir?", top_k=2)
    assert len(chunks) > 0
    assert any("parol" in c.filename.lower() for c, _ in chunks)
    print(f"[PASS] test_rag_search: found {len(chunks)} relevant chunks")

    # Ask RAG via API
    rag_payload = {"question": "Parol ne ilacıdır ve nasıl kullanılır?"}
    ask_resp = client.post("/api/rag/ask", json=rag_payload)
    assert ask_resp.status_code == 200
    ask_data = ask_resp.json()
    assert "answer" in ask_data
    assert len(ask_data["answer"]) > 10
    print(f"[PASS] test_rag_ask: answer received ({len(ask_data['answer'])} chars)")


def test_vision_parser_fallback():
    """Verify JSON and regex parsing of vision responses."""
    sample_json = '{"name": "Aprol Fort", "dosage": "550 mg", "category": "Ağrı Kesici", "instructions": "Tok karnına"}'
    parsed = ollama_service._parse_vision_response(sample_json)
    assert parsed["name"] == "Aprol Fort"
    assert parsed["dosage"] == "550 mg"
    assert parsed["instructions"] == "Tok karnına"

    sample_free_text = "The medicine shown in the image is Parol 500mg. It should be taken tok karnina."
    parsed2 = ollama_service._parse_vision_response(sample_free_text)
    assert "500" in parsed2["dosage"]
    assert parsed2["instructions"] == "Tok karnına"
    print("[PASS] test_vision_parser_fallback")


if __name__ == "__main__":
    test_root_status()
    test_medication_crud_and_daily_doses()
    test_rag_service()
    test_vision_parser_fallback()
    print("\n🎉 ALL İLAÇAI TESTS PASSED SUCCESSFULLY! 🎉")
