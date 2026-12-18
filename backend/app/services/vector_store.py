"""Thin wrapper around Chroma: add chunks, search top-k, reset the index."""

import chromadb
from pathlib import Path
from functools import lru_cache 
from backend.app.config import settings
from backend.app.services.embedder import get_embeddings 
from rank_bm25 import BM25Okapi



class VectorStore():
    def __init__(self,Embd_obj, persist_dir,name):
        self._embd_fn = Embd_obj
        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self.coll_name = name
        self._col = self._make_collection()
        self._cached_search = lru_cache(maxsize=120)(self._uncached_search)

    def _hybrid_search(self,query:str, vector_res: dict, k: int=4, rrf_k:int = 60)->list[dict]:
        # 1. Fetch all stored chunks from Chroma for BM25 keyword scoring
        all_data = self._col.get(include=["documents","metadatas"])
        all_ids = all_data["ids"]
        all_docs = all_data["documents"] or []
        all_metas = all_data["metadatas"] or [{} for _ in all_ids]

        if not all_ids:
            return []

        # scoring document with BM25
        tokenized_corpus = [doc.lower().split() for doc in all_docs]
        bm25 = BM25Okapi(tokenized_corpus)
        bm25_scores = bm25.get_scores(query.lower().split())

        bm25_ranked = sorted(
            zip(all_ids, bm25_scores), key=lambda x: x[1], reverse=True
        )[: k*2]

        # map chunk id -> (text, metadata, vector_distance)
        doc_lookup = {
            doc_id: {"text":text, "metadata": meta or {}, "distance":None}
            for doc_id, text, meta in zip(all_ids,all_docs, all_metas)
        }
        for doc_id, dist in zip(vector_res["ids"][0], vector_res["distances"][0]):
            if doc_id in doc_lookup:
                doc_lookup[doc_id]["distance"] = dist

        # combine BM25 rank + vector rank via reciprocal rank fusion
        rrf_scores: dict[str,float] = {}

        for rank, (doc_id, score) in enumerate(bm25_ranked, start=1):
            if score > 0:
                rrf_scores[doc_id] = rrf_scores.get(doc_id,0.0) +1.0/(rrf_k + rank)

        for rank, doc_id in enumerate(vector_res["ids"][0], start=1):
            rrf_scores[doc_id] = rrf_scores.get(doc_id,0.0) + 1.0/ (rrf_k + rank)

        top_ids = sorted(rrf_scores,key=lambda did:rrf_scores[did],reverse=True)[:k]

        return [
            {
                "text": doc_lookup[did]["text"],
                "metadata": doc_lookup[did]["metadata"],
                "distance": doc_lookup[did]["distance"],
                "rrf_score": round(rrf_scores[did], 6),
                "source": (doc_lookup[did]["metadata"] or {}).get("source", "None"),
            }
            for did in top_ids
        ]


    def _make_collection(self):
        # cosine distance: 0 = identical, larger = less similar
        try:    
            return self._client.get_or_create_collection(
                self.coll_name, metadata={"hnsw:space": "cosine"}
            )
        except Exception as e:
            print(f"error occured at vector_store/make_collection {e}")
            raise

    def add(self, texts: list[str], metadatas: list[dict], ids) -> None:
        try:
            if not texts:
                return
            # Chroma rejects None metadata values, so drop them (e.g. page=None for .txt)
            clean = [{k: v for k, v in m.items() if v is not None} for m in metadatas]
            self._col.upsert(
                ids=ids, documents=texts, embeddings=self._embd_fn.embed_documents(texts), metadatas=clean
            )
        except Exception as e:
            print(f"error occured at add func in vector store while adding id: {e}")
            raise
    
    # improving the retrivals
    # using similarity search if cosine distance is less than 0.8 else triggering hybrid search for better retrival 
    # for cashing the response 
    def _uncached_search(self, query:str , k: int = 4) -> list[dict]:
        n = self._col.count()
        if n == 0:
            return []

        query = self._raw_question

        res = self._col.query(
            query_embeddings=self._embd_fn.embed_query(query), n_results=min(k, n)
        )
        relevant_docs = [
            {"text": text, "metadata": metadata or {}, "distance": distance,
             "source": (metadata or {}).get("source", "None")}
            for text, metadata, distance in zip(
                res["documents"][0], res["metadatas"][0], res["distances"][0]
            )
            if distance <= 0.8
        ]
        if relevant_docs:
            return relevant_docs
        return self._hybrid_search(query=query, vector_res=res)

    def search(self, query: str, k: int = 4) -> list[dict]:
        # Normalize casing and extra spaces so "What is X?" and "what is x?" share a cache entry
        normalized = " ".join(query.strip().lower().split())
        self._raw_question = query
        return self._cached_search(normalized, k)
        

    def has_document(self,doc_id: str)->bool:
        res = self._col.get(where={"doc_id":doc_id},limit=1,include=[])
        return len(res['ids'])>0

    def count(self) -> int:
        return self._col.count()

    def reset(self) -> None:
        self._client.delete_collection(self.coll_name)
        self._coll = self._make_collection()
     
@lru_cache(maxsize=1)
def get_store()->VectorStore:
    return VectorStore(get_embeddings(),settings.vector_db_dir,settings.collection_name)


