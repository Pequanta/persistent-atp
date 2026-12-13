import Mathlib

theorem p01_control : ∀ {S : Type _} (op : S → S → S), (∀ a b : S, op (op a b) a = b) → ∀ a b : S, op a (op b a) = b := by
  intro S op h a b
  have step := h (op b a) b
  rw [h b a] at step
  exact step

theorem p01_candidate_fails :
    (∀ a b : Bool, Bool.xor (Bool.xor a b) a = b) ∧
    ¬ (∀ a b : Bool, Bool.xor (Bool.xor a (Bool.xor b a)) a = b) := by
  decide

theorem P08_duplicate : (∀ (N : ℕ), 1 ≤ N → ∀ (a b c : Fin N → ℤ), (∀ j : Fin N, Odd (a j) ∨ Odd (b j) ∨ Odd (c j)) → ∃ r s t : ℤ, (4 * (N : ℝ) / 7) ≤ ((Finset.univ.filter (fun j : Fin N => Odd (r * a j + s * b j + t * c j))).card : ℝ)) =
    (∀ (N : ℕ), 1 ≤ N → ∀ (a b c : Fin N → ℤ), (∀ j : Fin N, Odd (a j) ∨ Odd (b j) ∨ Odd (c j)) → ∃ r s t : ℤ, (4 * (N : ℝ)) / 7 ≤ ((Finset.univ.filter (fun j => Odd (r * a j + s * b j + t * c j))).card : ℝ)) := by
  rfl

theorem P09_duplicate : (∀ n : ℕ, 0 < n → ∃ (m : ℕ) (f : Fin m → ℕ), (∀ i, ∃ p q : ℕ, f i = 2 ^ p * 3 ^ q) ∧ (∑ i, f i) = n ∧ (∀ i j : Fin m, i ≠ j → ¬ f i ∣ f j)) =
    (∀ n : Nat, 0 < n → ∃ (m : Nat) (f : Fin m → Nat), (∀ i : Fin m, ∃ p q : Nat, f i = 2^p * 3^q) ∧ (Finset.univ.sum (fun i : Fin m => f i) = n) ∧ (∀ i j : Fin m, i ≠ j → ¬ (f i ∣ f j))) := by
  rfl

#print axioms p01_control

#print axioms p01_candidate_fails

#print axioms P08_duplicate

#print axioms P09_duplicate
