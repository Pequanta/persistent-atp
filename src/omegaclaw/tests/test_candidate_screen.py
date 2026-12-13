import pytest

from omegaclaw.candidate_screen import finite_witness

LAW = "∀ {T : Type _} (f : T → T → T), (∀ x y : T, f (f x y) x = y) → ∀ a b : T, "


def test_countermodel_and_valid_consequence():
    assert finite_witness(LAW + "f a (f b a) = b") is None
    assert finite_witness(LAW + "f (f a (f b a)) a = b") == {
        "domain": [0, 1], "table_row_major": [0, 1, 1, 0], "arguments": [1, 0]}


@pytest.mark.parametrize("term", ["True", "f a c = b", "f a b = a ∧ False",
                                  "f a b = b -- x", "(" * 200 + "f a b = b", "a = b)"])
def test_unsupported_laws_are_not_filtered(term):
    assert finite_witness(LAW + term) is None
