"""Print keyword vs semantic top-5 side by side for a few queries.
Run from the backend folder:
    python -m scripts.compare_search
This is a visual comparison for you to judge, not an accuracy measurement.
"""
from app.core.database import SessionLocal, init_db
from app.services.embedding_service import semantic_search
from app.services.rag_retrieval import _lexical_search

QUERIES = [
    "python developer looking for a remote internship",
    "someone who builds and deploys machine learning models",
    "mobile app developer",
    "keep servers reliable and automate deployments",
    "frontend web developer who likes React",
    "write smart contracts for blockchain",
]


def main() -> None:
    init_db()
    with SessionLocal() as db:
        for query in QUERIES:
            print("=" * 78)
            print(f"QUERY: {query}")
            keyword = _lexical_search(db, query, 5)
            semantic = semantic_search(db, query, 5)
            print(f"\n  {'KEYWORD':<38}{'SEMANTIC'}")
            for i in range(5):
                left = f"{keyword[i].job.id:>2} {keyword[i].job.title[:26]} {keyword[i].score:.2f}" if i < len(keyword) else ""
                right = f"{semantic[i][0].id:>2} {semantic[i][0].title[:26]} {semantic[i][1]:.2f}" if i < len(semantic) else ""
                print(f"  {left:<38}{right}")
        print("=" * 78)


if __name__ == "__main__":
    main()