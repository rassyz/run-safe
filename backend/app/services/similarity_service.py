import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

def cosine_similarity_user(user_vector, archetypes):
    """
    user_vector: np.array, profil latihan pengguna
    archetypes: dict {"beginner": [...], "endurance": [...], ...}
    """
    similarities = {}
    for label, vector in archetypes.items():
        similarities[label] = float(cosine_similarity([user_vector], [vector])[0][0])
    best_match = max(similarities, key=similarities.get)
    return {"best_match": best_match, "scores": similarities}
