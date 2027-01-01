import pytest
from backend import store


def test_chroma_refreshes_when_vectors_or_ids_change(tmp_path, monkeypatch, caplog):
    chromadb = pytest.importorskip('chromadb')
    from chromadb.config import Settings
    monkeypatch.setattr(store, 'DATA', tmp_path)
    original = [{'chunk_id': 1, 'vector': '[1.0, 0.0]'}]
    changed_vector = [{'chunk_id': 1, 'vector': '[0.0, 1.0]'}]
    changed_id = [{'chunk_id': 2, 'vector': '[1.0, 0.0]'}]
    assert store.semantic_scores(original, [1.0, 0.0])[0] == pytest.approx(1.0)
    client = chromadb.PersistentClient(path=str(tmp_path / 'chroma'), settings=Settings(anonymized_telemetry=False))
    collection_id = client.get_collection('campusgpt', embedding_function=None).id
    assert store.semantic_scores(original, [1.0, 0.0])[0] == pytest.approx(1.0)
    assert client.get_collection('campusgpt', embedding_function=None).id == collection_id
    assert store.semantic_scores(changed_vector, [1.0, 0.0])[0] == pytest.approx(0.0)
    assert store.semantic_scores(changed_id, [1.0, 0.0])[0] == pytest.approx(1.0)
    assert not any('Chroma unavailable' in record.message for record in caplog.records)
