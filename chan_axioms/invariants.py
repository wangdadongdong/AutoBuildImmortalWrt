"""Invariant checkers I1–I6 (strict: no 串, no 跳)."""

from __future__ import annotations

from dataclasses import dataclass

from .types import Fenxing, Move, Pivot


class InvariantError(ValueError):
    """Raised when a structure violates the axiom system's invariants."""


@dataclass(frozen=True, slots=True)
class CheckResult:
    ok: bool
    violations: tuple[str, ...]

    def raise_if_failed(self) -> None:
        if not self.ok:
            raise InvariantError("; ".join(self.violations))


def check_pivot(p: Pivot) -> CheckResult:
    errs: list[str] = []

    # I1 — level 0 ↔ single K-line
    if p.level == 0:
        if p.kline is None:
            errs.append("I1: level-0 pivot missing kline")
        if p.constituents:
            errs.append("I1: level-0 pivot must not have constituents")
    else:
        if p.kline is not None:
            errs.append("I1: level>=1 pivot must not carry kline")
        # I2 — ≥3 constituents, all moves at level n-1
        if len(p.constituents) < 3:
            errs.append("I2: level>=1 pivot needs ≥3 constituent moves")
        expected = p.level - 1
        for i, m in enumerate(p.constituents):
            if m.level != expected:
                errs.append(
                    f"I4/I5: constituent[{i}] level {m.level} != {expected} (串/跳)"
                )
        # I6 — minimum span: ≥5 level-(n-1) pivots across the first 3 moves
        # (3 moves + 2 shared junctions ⇒ at least 5 atomic units at base of those moves)
        if len(p.constituents) >= 3:
            span = _junction_aware_span(p.constituents[:3])
            if span < 5:
                errs.append(
                    f"I6: first-three-move span {span} < 5 (min higher-level pivot)"
                )

    return CheckResult(ok=not errs, violations=tuple(errs))


def check_move(m: Move) -> CheckResult:
    errs: list[str] = []
    for i, p in enumerate(m.pivots):
        if p.level != m.level:
            errs.append(f"I5: move pivot[{i}] level {p.level} != move {m.level} (串)")
        sub = check_pivot(p)
        if not sub.ok:
            errs.extend(f"move.pivot[{i}]: {v}" for v in sub.violations)
    return CheckResult(ok=not errs, violations=tuple(errs))


def check_fenxing(f: Fenxing) -> CheckResult:
    errs: list[str] = []
    # I3
    if f.first.direction == f.second.direction:
        errs.append("I3: fenxing moves not opposite")
    if f.first.level != f.level or f.second.level != f.level:
        errs.append("I3/I5: fenxing move level mismatch (串)")
    if f.shared.level != f.level:
        errs.append("I3: shared pivot level mismatch")
    for label, m in (("first", f.first), ("second", f.second)):
        sub = check_move(m)
        if not sub.ok:
            errs.extend(f"fenxing.{label}: {v}" for v in sub.violations)
    return CheckResult(ok=not errs, violations=tuple(errs))


def check_all(*objs: Pivot | Move | Fenxing) -> CheckResult:
    errs: list[str] = []
    for o in objs:
        if isinstance(o, Pivot):
            r = check_pivot(o)
        elif isinstance(o, Move):
            r = check_move(o)
        elif isinstance(o, Fenxing):
            r = check_fenxing(o)
        else:
            errs.append(f"unknown object type {type(o)}")
            continue
        errs.extend(r.violations)
    return CheckResult(ok=not errs, violations=tuple(errs))


def _junction_aware_span(moves: tuple[Move, ...]) -> int:
    """
    Count level-n pivots across consecutive moves, merging shared endpoints.

    moves[i].end == moves[i+1].start ⇒ counted once (分型共享).
    """
    if not moves:
        return 0
    total = moves[0].span_count
    for prev, cur in zip(moves, moves[1:]):
        total += cur.span_count
        if _endpoint_equal(prev.end, cur.start):
            total -= 1
    return total


def _endpoint_equal(a: Pivot, b: Pivot) -> bool:
    if a.level != b.level:
        return False
    if a.level == 0:
        return (
            a.kline is not None
            and b.kline is not None
            and a.kline.t == b.kline.t
        )
    return a.interval == b.interval
