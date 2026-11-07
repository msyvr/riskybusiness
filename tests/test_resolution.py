"""The resolution re-run (week 3 B4): at the proposal's assumptions it gives back the proposal's
numbers (Appendix A: about 11 points paired at 30% discordance; about 14 for the effort
interaction on 200 tasks and 20 for the load interaction on 100), and it moves the right way."""

import pytest

from yjyu import resolution as res


def test_majority_of_three():
    assert res.majority_prob(0.5) == pytest.approx(0.5)
    assert res.majority_prob(0.9) == pytest.approx(0.972)
    assert res.majority_prob(0.0) == 0 and res.majority_prob(1.0) == pytest.approx(1)


def test_paired_resolution_gives_the_proposals_11_points():
    assert res.paired_resolution(200, 0.30) == pytest.approx(0.108, abs=0.002)


def test_paired_resolution_is_not_detected_when_the_exact_test_cannot_reach_alpha():
    """Week 3 (Yehuda, #51): discordance 0.02 on 200 tasks is about 4 discordant pairs, and the exact
    two-sided McNemar test needs 6, all one way, for p below 0.05. The normal approximation would print
    2.0 points there; the answer is not detected. At 0.06 (about 12 pairs) the approximation stands."""
    assert res.exact_mcnemar_ceiling(200, 0.02) == pytest.approx(0.215, abs=0.005)
    assert res.paired_resolution(200, 0.02) is None and res.paired_resolution(200, 0.03) is None
    assert res.paired_resolution(200, 0.06) == pytest.approx(0.048, abs=0.002)
    assert res.paired_resolution(400, 0.03) is not None  # twice the tasks: about 12 pairs expected


def test_paired_resolution_grows_with_discordance_and_shrinks_with_n():
    assert res.paired_resolution(200, 0.20) < res.paired_resolution(200, 0.30) < res.paired_resolution(200, 0.45)
    assert res.paired_resolution(400, 0.30) < res.paired_resolution(200, 0.30) < res.paired_resolution(100, 0.30)
    assert res.paired_resolution(0, 0.30) is None and res.paired_resolution(200, 0.0) is None


def test_the_proposals_assumptions_imply_about_30_percent_discordance():
    assert res.expected_discordance(res.SIGMA) == pytest.approx(0.31, abs=0.02)


def test_sigma_is_recovered_from_discordance():
    sigma = res.sigma_for_discordance(res.expected_discordance(1.2))
    assert sigma == pytest.approx(1.2, abs=0.02)
    assert res.sigma_for_discordance(0.99) is None  # no heterogeneity gives that much


def test_effect_is_on_the_per_task_majority_scale():
    shift = res.logit_shift(1.5, 0.5, 0.20)
    assert res._mean_majority(shift, 1.5, 0.5) - res._mean_majority(0.0, 1.5, 0.5) == pytest.approx(0.20, abs=1e-6)


def test_interaction_resolution_gives_the_proposals_numbers():
    # Fewer simulated studies than the default 2,000, so the tolerance is wider.
    assert res.interaction_resolution(200, reps=400) == pytest.approx(0.14, abs=0.025)
    assert res.interaction_resolution(100, reps=400) == pytest.approx(0.20, abs=0.03)


def test_resolution_table_defaults_and_measured():
    rows, info = res.resolution_table(reps=200)
    assert [r.n_tasks for r in rows] == [200, 200, 200, 200, 100]
    assert info["measured"] is False and info["sigma"] == res.SIGMA
    assert rows[0].resolution == pytest.approx(0.108, abs=0.002)
    rows2, info2 = res.resolution_table(discordance=0.25, discordance_a=0.40, reps=200)
    assert info2["measured"] and info2["sigma"] > res.SIGMA  # lower discordance means more heterogeneous tasks
    assert rows2[0].resolution < rows[0].resolution < rows2[1].resolution


def test_discordance_below_the_effect_fits_no_sigma():
    rows, info = res.resolution_table(discordance=0.15, reps=50)
    assert info["sigma"] is None and "--effect" in info["note"]
    assert rows[0].resolution is not None and rows[2].resolution is None  # paired still computed


def test_baseline_of_zero_is_clamped():
    _, info = res.resolution_table(discordance=0.30, baseline=0.0, reps=50)
    assert info["baseline"] == 0.02
