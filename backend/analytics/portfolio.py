"""
EdgeFootball AI — Paper Portfolio engine.

Simulated bankroll only (R10,000 starting balance, ZAR). No real
wagering. The ledger persists to a local JSON file so cloud runs and the
frontend can share state.
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .. import config


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Transaction:
    id: str
    placed_at: str
    match_id: str
    competition: str
    market: str
    selection: str
    bookmaker: str
    odds: float
    stake: float
    model_probability: float
    ev_pct: float
    status: str = "pending"          # pending | won | lost | void
    pnl: float = 0.0
    settled_at: Optional[str] = None

    @classmethod
    def new(cls, **kwargs) -> "Transaction":
        return cls(id=uuid.uuid4().hex[:12], placed_at=_now_iso(), **kwargs)


@dataclass
class Portfolio:
    starting_balance: float = config.INITIAL_PORTFOLIO_BALANCE
    balance: float = config.INITIAL_PORTFOLIO_BALANCE
    transactions: List[Transaction] = field(default_factory=list)

    # ------------------------------------------------------------------ #

    @classmethod
    def load(cls, path: str) -> "Portfolio":
        if not os.path.exists(path):
            return cls()
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        portfolio = cls(
            starting_balance=float(data.get("starting_balance", config.INITIAL_PORTFOLIO_BALANCE)),
            balance=float(data.get("balance", config.INITIAL_PORTFOLIO_BALANCE)),
        )
        portfolio.transactions = [Transaction(**t) for t in data.get("transactions", [])]
        return portfolio

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        payload = {
            "starting_balance": self.starting_balance,
            "balance": self.balance,
            "transactions": [asdict(t) for t in self.transactions],
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)

    # ------------------------------------------------------------------ #

    def place(
        self,
        match_id: str,
        competition: str,
        market: str,
        selection: str,
        bookmaker: str,
        odds: float,
        stake: float,
        model_probability: float,
        ev_pct: float,
    ) -> Transaction:
        if odds <= 1.0:
            raise ValueError("Decimal odds must be greater than 1.0.")
        if stake <= 0:
            raise ValueError("Stake must be positive.")
        if stake > self.balance:
            raise ValueError(f"Stake {stake} exceeds balance {self.balance}.")

        tx = Transaction.new(
            match_id=match_id,
            competition=competition,
            market=market,
            selection=selection,
            bookmaker=bookmaker,
            odds=odds,
            stake=stake,
            model_probability=model_probability,
            ev_pct=ev_pct,
        )
        self.balance -= stake
        self.transactions.append(tx)
        return tx

    def settle(self, transaction_id: str, won: bool, void: bool = False) -> Transaction:
        tx = self._find(transaction_id)
        if tx.status != "pending":
            raise ValueError(f"Transaction {transaction_id} is already {tx.status}.")

        if void:
            tx.status = "void"
            tx.pnl = 0.0
            self.balance += tx.stake
        elif won:
            tx.status = "won"
            tx.pnl = tx.stake * (tx.odds - 1.0)
            self.balance += tx.stake + tx.pnl
        else:
            tx.status = "lost"
            tx.pnl = -tx.stake
        tx.settled_at = _now_iso()
        return tx

    def _find(self, transaction_id: str) -> Transaction:
        for tx in self.transactions:
            if tx.id == transaction_id:
                return tx
        raise KeyError(f"Transaction not found: {transaction_id}")

    # ------------------------------------------------------------------ #

    @property
    def pending(self) -> List[Transaction]:
        return [t for t in self.transactions if t.status == "pending"]

    @property
    def settled(self) -> List[Transaction]:
        return [t for t in self.transactions if t.status in {"won", "lost", "void"}]

    def summary(self) -> Dict[str, object]:
        settled = self.settled
        staked = sum(t.stake for t in settled if t.status != "void")
        profit = sum(t.pnl for t in settled)
        roi = (profit / staked * 100.0) if staked > 0 else 0.0
        wins = sum(1 for t in settled if t.status == "won")
        losses = sum(1 for t in settled if t.status == "lost")
        return {
            "starting_balance": self.starting_balance,
            "balance": round(self.balance, 2),
            "open_positions": len(self.pending),
            "settled": len(settled),
            "wins": wins,
            "losses": losses,
            "profit": round(profit, 2),
            "roi_pct": round(roi, 2),
            "hit_rate_pct": round(wins / (wins + losses) * 100.0, 2) if (wins + losses) else 0.0,
        }

    def equity_curve(self) -> List[float]:
        """Balance over time: start, then after each settlement."""
        curve = [self.starting_balance]
        running = self.starting_balance
        for tx in sorted(self.settled, key=lambda t: t.settled_at or ""):
            running += tx.pnl
            curve.append(running)
        # include stake deduction for still-open positions as the final point
        open_stakes = sum(t.stake for t in self.pending)
        curve.append(running - open_stakes)
        return curve

    def max_drawdown_pct(self) -> float:
        curve = self.equity_curve()
        peak = curve[0]
        max_dd = 0.0
        for value in curve:
            peak = max(peak, value)
            if peak > 0:
                max_dd = max(max_dd, (peak - value) / peak)
        return round(max_dd * 100.0, 2)

    # ------------------------------------------------------------------ #

    @classmethod
    def from_transactions(
        cls,
        transactions: List["Transaction"],
        starting_balance: Optional[float] = None,
    ) -> "Portfolio":
        """
        Rebuild ledger state by replaying placements and settlements in
        placement order — the Supabase-backed reconstruction path used by
        CI, where no local portfolio.json exists between runs.
        """
        sb = config.INITIAL_PORTFOLIO_BALANCE if starting_balance is None else starting_balance
        txs = sorted(transactions, key=lambda t: t.placed_at)
        portfolio = cls(starting_balance=sb, balance=sb, transactions=txs)
        for tx in txs:
            portfolio.balance -= tx.stake
            if tx.status == "won":
                portfolio.balance += tx.stake + tx.pnl
            elif tx.status == "void":
                portfolio.balance += tx.stake
        portfolio.balance = round(portfolio.balance, 2)
        return portfolio


def fractional_kelly_stake(
    balance: float,
    probability: float,
    odds: float,
    fraction: float = config.PAPER_KELLY_FRACTION,
    max_pct: float = config.PAPER_MAX_STAKE_PCT,
    min_stake: float = config.PAPER_MIN_STAKE,
) -> float:
    """
    Quarter-Kelly stake for a value bet, capped at `max_pct` of the current
    balance. Returns 0.0 when the edge is negative or balance is too low.
    """
    if odds <= 1.0 or probability <= 0.0 or balance <= 0.0:
        return 0.0
    kelly = (probability * odds - 1.0) / (odds - 1.0)
    if kelly <= 0.0:
        return 0.0
    stake = round(balance * min(kelly * fraction, max_pct), 2)
    if stake < min_stake:
        stake = min_stake if balance >= min_stake else 0.0
    return min(stake, round(balance, 2))
