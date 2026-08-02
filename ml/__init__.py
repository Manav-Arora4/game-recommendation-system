"""
Steam Game Recommender — ML Package
=====================================
Contains the full hybrid recommendation pipeline:
  - preprocessing : data cleaning and sparse matrix construction
  - embeddings    : Sentence Transformer game embeddings + FAISS index
  - collaborative : LightFM collaborative filtering
  - content_based : FAISS ANN content-based recommendations
  - ranking       : Popularity model + hybrid score assembly
  - predict       : HybridRecommender inference class
  - evaluation    : Offline evaluation metrics
"""

__version__ = "1.0.0"
