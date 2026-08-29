"""
Strict two-layer self-similar Chan axioms
========================================

Ontology (ONLY three sorts — no 笔, no 线段, no third counting layer)
--------------------------------------------------------------------
  中枢  Pivot(n)
  走势  Move(n)
  分型  Fenxing(n)     # derived junction, not a generator of a new sort

Levels n ∈ ℕ₀.  The theory is strictly self-similar in n.

Primitive carrier at n = 0: merged K-lines (after inclusion).
At n ≥ 0, a 中枢 sequence plays the role of the carrier for level n+1.


Definitions
-----------
D0. Interval
    I = [ℓ, h] with ℓ ≤ h.  Overlap I∩J nonempty iff ℓ_I ≤ h_J ∧ ℓ_J ≤ h_I.

D1. Direction
    D ∈ {+1, −1}.  Opposite: −D.

D2. 中枢 (Pivot)
    Z = (n, I, …) with level(Z)=n and interval(Z)=I.
    Notation: ZD=ℓ, ZG=h.

D3. 走势 (Move)
    M = (n, D, ⟨Z₁,…,Z_k⟩), k≥1, every Z_i has level n, time-ordered.
    start(M)=Z₁, end(M)=Z_k.

D4. 分型 (Fenxing) — derived
    A pair (M_a, M_b) of level-n 走势 is a 分型 iff
      (i)  D(M_a) = −D(M_b)
      (ii) end(M_a) = start(M_b) = Z*   (identical 中枢)
    Kind:  TOP  if D(M_a)=+1;  BOTTOM if D(M_a)=−1.
    Shared 中枢 of the 分型: Z*.


Axioms
------
A0. Inclusion (carrier normalization at n=0)
    Adjacent included K-lines are merged before any structure is read.
    (Does not create a new sort.)

A1. Base 中枢
    Every merged K-line is exactly one level-0 中枢, with I=[low,high].
    No other level-0 中枢 exists.

A2. 走势 well-formedness
    All 中枢 in a 走势 share one level; direction is unique.

A3. 分型 existence
    分型 is exactly D4.  It is not a 中枢 and not a 走势.

A4. Carrier direction
    On a carrier sequence ⟨C_i⟩ (K-lines at n=0, or 中枢_n as pseudo-bars):
      dir(C_i) ∈ {+1,−1} is defined (OHLC at n=0; midpoint step at n≥1).
    Local reverse:
      Reverse(i)  :⇔  dir(C_{i−1}) = dir(C_{i+1}) = −dir(C_i).

A5. Inductive 中枢  (THE only generative step n → n+1)
    Let ⟨C_i⟩ be the level-n carrier (中枢_n sequence; at n=0, K-line 中枢).
    Geometric 分型 middles on ⟨C_i⟩:
      Top(i)    :⇔  C_i has highest high and highest low among {C_{i−1},C_i,C_{i+1}}
      Bottom(i) :⇔  C_i has lowest  high and lowest  low among {C_{i−1},C_i,C_{i+1}}

    Alternation: consecutive same-kind middles collapse to the more extreme one.

    Generation:
      If Top(i) and Bottom(j) (i≠j) are adjacent in the alternation chain, and
      ∃ m strictly between i and j with Reverse(m),
      then there exists exactly one level-(n+1) 中枢 Z whose
        • temporal support is the carrier segment from min(i,j) to max(i,j),
        • interval I(Z) = [low of the BOTTOM middle, high of the TOP middle].

    Nothing else generates a level-(n+1) 中枢.

A6. Self-similarity
    A1–A5 at level n+1 use the sequence of 中枢_{n+1} as carrier exactly as
    A1–A5 at level 0 use K-line 中枢.  Same predicates, same sorts.

A7. No mix (不串)
    Every part of a level-(n+1) object is built only from level-n objects.

A8. No skip (不跳)
    No rule yields level n+k for k≥2 in one step.

A9. Excluded sorts (cancelled)
    「笔」「线段」are NOT sorts of the theory.
    缠总三层递归（分型→笔→线段/中枢计数）is NOT an axiom schema here.
    What colloquial speech called「笔」is only an informal name for a
    level-(n+1) 中枢 produced by A5 — it has no independent definition.


Theorems (sketch)
-----------------
T1. Minimal carrier length for a new 中枢
    A5 needs two 分型 middles plus ≥1 reverse bar between them ⇒
    at least 5 carrier units in the local window (two 3-windows with gap).

T2. Unambiguity
    Given a carrier sequence, the alternation+A5 scan yields a unique
    sequence of level-(n+1) 中枢 (deterministic; no competing schemas).

T3. Strict stratification
    By A7–A8 the level filtration is a chain, not a DAG with cross-level edges.
"""

from __future__ import annotations

# Machine-checkable names for the axiom identifiers (documentation anchors).
AXIOM_IDS = (
    "A0_inclusion",
    "A1_base_pivot",
    "A2_move",
    "A3_fenxing",
    "A4_carrier_direction",
    "A5_inductive_pivot",
    "A6_self_similarity",
    "A7_no_mix",
    "A8_no_skip",
    "A9_no_bi_no_xianduan",
)

SORTS = ("Pivot", "Move", "Fenxing")  # Fenxing derived
CANCELLED_SORTS = ("Bi", "Xianduan")
