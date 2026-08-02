"""
Unit Tests — ML Pipeline
==========================
Tests core ML functions without requiring trained models or full dataset.
Uses synthetic toy data throughout.
"""

import sys
from pathlib import Path
import numpy as np
import pytest
from scipy import sparse

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


# ─── Tests: Evaluation Metrics ────────────────────────────────────────────────

from ml.evaluation import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    average_precision_at_k,
    hit_rate_at_k,
    catalog_coverage,
    novelty_score,
    intra_list_diversity,
    create_train_test_split,
)


class TestPrecisionAtK:
    def test_perfect_precision(self):
        recs = [1, 2, 3, 4, 5]
        relevant = {1, 2, 3, 4, 5}
        assert precision_at_k(recs, relevant, 5) == 1.0

    def test_zero_precision(self):
        recs = [1, 2, 3]
        relevant = {10, 20, 30}
        assert precision_at_k(recs, relevant, 3) == 0.0

    def test_partial_precision(self):
        recs = [1, 2, 3, 4, 5]
        relevant = {1, 3, 5}
        assert precision_at_k(recs, relevant, 5) == pytest.approx(3/5)

    def test_truncates_at_k(self):
        recs = [1, 2, 3, 4, 5]
        relevant = {4, 5}
        # Only look at top 3: none are relevant
        assert precision_at_k(recs, relevant, 3) == 0.0

    def test_k_zero_returns_zero(self):
        assert precision_at_k([1, 2, 3], {1, 2}, 0) == 0.0


class TestRecallAtK:
    def test_perfect_recall(self):
        recs = [1, 2, 3]
        relevant = {1, 2, 3}
        assert recall_at_k(recs, relevant, 3) == 1.0

    def test_empty_relevant(self):
        assert recall_at_k([1, 2, 3], set(), 3) == 0.0

    def test_partial_recall(self):
        recs = [1, 2, 3, 4, 5]
        relevant = {1, 2, 10, 20}
        assert recall_at_k(recs, relevant, 5) == pytest.approx(2/4)


class TestNDCGAtK:
    def test_perfect_ndcg(self):
        """Ideal ranking: all relevant items at the top."""
        recs = [1, 2, 3]
        relevant = {1, 2, 3}
        assert ndcg_at_k(recs, relevant, 3) == pytest.approx(1.0)

    def test_zero_ndcg(self):
        recs = [1, 2, 3]
        relevant = {4, 5, 6}
        assert ndcg_at_k(recs, relevant, 3) == 0.0

    def test_order_matters(self):
        """Better ranking (relevant first) should score higher."""
        relevant = {1, 2}
        good_order = [1, 2, 3, 4, 5]     # relevant items first
        bad_order  = [3, 4, 5, 1, 2]     # relevant items last

        good_score = ndcg_at_k(good_order, relevant, 5)
        bad_score  = ndcg_at_k(bad_order,  relevant, 5)
        assert good_score > bad_score

    def test_no_relevant_items_in_k(self):
        recs = [10, 20, 30]
        relevant = {1, 2, 3}
        assert ndcg_at_k(recs, relevant, 3) == 0.0


class TestAveragePrecisionAtK:
    def test_perfect_map(self):
        recs = [1, 2, 3]
        relevant = {1, 2, 3}
        assert average_precision_at_k(recs, relevant, 3) == pytest.approx(1.0)

    def test_order_affects_map(self):
        relevant = {1, 3}
        recs_good = [1, 3, 5]   # both hits early
        recs_bad  = [5, 1, 3]   # hits come later

        assert average_precision_at_k(recs_good, relevant, 3) > \
               average_precision_at_k(recs_bad, relevant, 3)


class TestHitRateAtK:
    def test_hit(self):
        assert hit_rate_at_k([1, 2, 3], {3}, 3) == 1.0

    def test_miss(self):
        assert hit_rate_at_k([1, 2, 3], {4, 5}, 3) == 0.0

    def test_hit_outside_k(self):
        """Item is relevant but outside the top-K window."""
        assert hit_rate_at_k([1, 2, 3, 4, 5], {5}, 3) == 0.0


class TestSystemMetrics:
    def test_catalog_coverage_full(self):
        recs = [[1, 2, 3], [4, 5, 6]]
        assert catalog_coverage(recs, total_items=6) == 1.0

    def test_catalog_coverage_partial(self):
        recs = [[1, 2], [1, 2]]
        assert catalog_coverage(recs, total_items=10) == pytest.approx(0.2)

    def test_novelty_lower_pop_means_higher_novelty(self):
        """A less popular item should have higher novelty."""
        pop_scores = {1: 0.9, 2: 0.01}
        high_pop_list = [[1], [1]]
        low_pop_list  = [[2], [2]]

        high_novelty = novelty_score(high_pop_list, pop_scores)
        low_novelty  = novelty_score(low_pop_list, pop_scores)
        assert low_novelty > high_novelty

    def test_diversity_identical_tags(self):
        """Games with identical tags = 0 diversity."""
        tags = {1: {"Action", "RPG"}, 2: {"Action", "RPG"}}
        score = intra_list_diversity([1, 2], tags)
        assert score == pytest.approx(0.0)

    def test_diversity_disjoint_tags(self):
        """Games with completely different tags = 1.0 diversity."""
        tags = {1: {"Action"}, 2: {"Strategy"}}
        score = intra_list_diversity([1, 2], tags)
        assert score == pytest.approx(1.0)

    def test_diversity_single_item(self):
        """Can't compute diversity with only one item."""
        tags = {1: {"Action"}}
        assert intra_list_diversity([1], tags) == 0.0


class TestTrainTestSplit:
    def test_split_creates_holdout(self):
        """Test set should contain some interactions removed from train.
        Users need at least 2*min_test_interactions to be split, so we give
        each user 12 interactions (threshold default is min_test_interactions=3, need >=6).
        """
        n_users, n_items = 3, 20
        rows, cols = [], []
        for u in range(n_users):
            for i in range(12):   # 12 items each — well above the 6-item minimum
                rows.append(u)
                cols.append(u * 12 + i)
        data = [1.0] * len(rows)
        matrix = sparse.csr_matrix((data, (rows, cols)), shape=(n_users, n_users * 12))

        train, test_dict, train_dict = create_train_test_split(matrix, test_fraction=0.25, min_test_interactions=2)

        # Test set should exist
        assert len(test_dict) > 0

        # Train should have fewer nnz than original
        assert train.nnz < matrix.nnz

        # No overlap: test items should NOT be in train
        train_coo = train.tocoo()
        for user_row, test_items in test_dict.items():
            train_items_for_user = set(
                int(c) for u, c in zip(train_coo.row, train_coo.col)
                if u == user_row
            )
            overlap = test_items & train_items_for_user
            assert len(overlap) == 0, f"User {user_row}: test items leaked into train: {overlap}"

    def test_train_plus_test_covers_all_interactions(self):
        """All original interactions should be in either train or test."""
        rows = [0]*8 + [1]*8
        cols = list(range(8)) + list(range(8))
        data = [1.0]*16
        matrix = sparse.csr_matrix((data, (rows, cols)), shape=(2, 10))

        train, test_dict, train_dict = create_train_test_split(matrix, test_fraction=0.25)
        train_coo = train.tocoo()

        for user_row in range(2):
            train_items = set(
                int(c) for u, c in zip(train_coo.row, train_coo.col)
                if u == user_row
            )
            test_items = test_dict.get(user_row, set())
            all_items = train_items | test_items
            original = set(range(8))
            assert original == all_items


# ─── Tests: Ranking ───────────────────────────────────────────────────────────

from ml.ranking import PopularityRanker, HybridRanker


class TestHybridRankerWeights:
    def test_weights_must_sum_to_one(self):
        pop = PopularityRanker()
        with pytest.raises(AssertionError):
            HybridRanker(pop, cf_weight=0.5, cb_weight=0.5, pop_weight=0.5)

    def test_correct_weights_accepted(self):
        pop = PopularityRanker()
        ranker = HybridRanker(pop, cf_weight=0.5, cb_weight=0.3, pop_weight=0.2)
        assert ranker.cf_weight == pytest.approx(0.5)

    def test_normalization(self):
        pop = PopularityRanker()
        pop._scores = np.array([0.8], dtype=np.float32)
        pop._game_id_to_pop_idx = {100: 0}
        pop._loaded = True

        ranker = HybridRanker(pop, cf_weight=0.5, cb_weight=0.3, pop_weight=0.2)
        cf_scores = {100: 0.9}
        cb_scores = {100: 0.7}

        result = ranker.compute_hybrid_scores([100], cf_scores, cb_scores)
        assert 100 in result
        # Normalized CF and CB both become 0.5 (single item), pop=0.8
        # hybrid = 0.5*0.5 + 0.3*0.5 + 0.2*0.8 = 0.25+0.15+0.16 = 0.56
        assert result[100]["hybrid_score"] == pytest.approx(0.56, abs=0.01)

    def test_higher_cf_score_ranks_higher(self):
        pop = PopularityRanker()
        pop._scores = np.zeros(2, dtype=np.float32)
        pop._game_id_to_pop_idx = {1: 0, 2: 1}
        pop._loaded = True

        ranker = HybridRanker(pop, cf_weight=1.0, cb_weight=0.0, pop_weight=0.0)
        cf_scores = {1: 10.0, 2: 1.0}

        ranked = ranker.rank([1, 2], cf_scores=cf_scores, cb_scores={}, top_n=2, apply_diversity=False)
        assert ranked[0]["app_id"] == 1
        assert ranked[1]["app_id"] == 2


# ─── Tests: Content-Based ─────────────────────────────────────────────────────

from ml.content_based import get_library_embedding, build_cb_score_map


class TestLibraryEmbedding:
    def setup_method(self):
        """Create a tiny synthetic embedding matrix."""
        np.random.seed(42)
        self.embeddings = np.random.randn(10, 8).astype(np.float32)
        # L2-normalize
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        self.embeddings /= norms
        self.game_id_to_idx = {app_id: i for i, app_id in enumerate(range(100, 110))}

    def test_single_game(self):
        vec = get_library_embedding([100], self.game_id_to_idx, self.embeddings)
        assert vec is not None
        assert vec.shape == (8,)

    def test_uniform_weights(self):
        vec = get_library_embedding([100, 101], self.game_id_to_idx, self.embeddings)
        assert vec is not None
        assert np.linalg.norm(vec) == pytest.approx(1.0, abs=1e-5)

    def test_unknown_game_ignored(self):
        vec = get_library_embedding([100, 9999], self.game_id_to_idx, self.embeddings)
        # Should still work — 9999 is just skipped
        assert vec is not None

    def test_all_unknown_returns_none(self):
        vec = get_library_embedding([9998, 9999], self.game_id_to_idx, self.embeddings)
        assert vec is None

    def test_weighted_differs_from_uniform(self):
        uniform_vec = get_library_embedding(
            [100, 101], self.game_id_to_idx, self.embeddings, weights=None
        )
        weighted_vec = get_library_embedding(
            [100, 101], self.game_id_to_idx, self.embeddings, weights=[100.0, 0.01]
        )
        # With extreme weights, the result should differ from uniform
        assert not np.allclose(uniform_vec, weighted_vec)


class TestCBScoreMap:
    def test_normalizes_to_0_1(self):
        recs = [(1, 0.9), (2, 0.5), (3, -0.3)]
        result = build_cb_score_map(recs)
        for score in result.values():
            assert 0.0 <= score <= 1.0

    def test_empty_input(self):
        assert build_cb_score_map([]) == {}

    def test_ordering_preserved(self):
        """Higher raw score → higher normalized score."""
        recs = [(1, 0.9), (2, 0.1)]
        result = build_cb_score_map(recs)
        assert result[1] > result[2]
