import json
import re
from functools import lru_cache
from typing import List, Tuple

import numpy as np


COMMON_SKILLS = [
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "node",
    "fastapi",
    "django",
    "flask",
    "sql",
    "postgresql",
    "mongodb",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "redis",
    "rest",
    "git",
    "machine learning",
    "nlp",
]


@lru_cache(maxsize=1)
def _get_model():
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer("all-MiniLM-L6-v2")
    except Exception:
        return None


def embed_text(text: str) -> List[float]:
    model = _get_model()
    if model is None:
        tokens = re.findall(r"\w+", text.lower())
        bag = {}
        for tok in tokens:
            bag[tok] = bag.get(tok, 0) + 1
        # Sparse-ish hashed fallback vector for local bootstrapping
        vec = np.zeros(256, dtype=np.float32)
        for token, count in bag.items():
            vec[hash(token) % 256] += count
        norm = np.linalg.norm(vec)
        return (vec / norm).tolist() if norm else vec.tolist()
    emb = model.encode([text], normalize_embeddings=True)
    return emb[0].tolist()


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    a = np.array(vec_a, dtype=np.float32)
    b = np.array(vec_b, dtype=np.float32)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def extract_skills(text: str) -> List[str]:
    lowered = text.lower()
    found = [s for s in COMMON_SKILLS if s in lowered]
    return sorted(set(found))


def explain_match(profile_text: str, jd_text: str) -> Tuple[List[str], List[str]]:
    profile_skills = set(extract_skills(profile_text))
    jd_skills = set(extract_skills(jd_text))
    matched = sorted(profile_skills.intersection(jd_skills))
    missing = sorted(jd_skills.difference(profile_skills))
    return matched, missing


def score_job(profile_text: str, profile_vector_json: str, job_description: str):
    if profile_vector_json:
        profile_vector = json.loads(profile_vector_json)
    else:
        profile_vector = embed_text(profile_text)
    job_vector = embed_text(job_description)
    score = cosine_similarity(profile_vector, job_vector)
    matched, missing = explain_match(profile_text, job_description)
    score_percent = max(0.0, min(100.0, score * 100))
    return round(score_percent, 2), matched, missing
