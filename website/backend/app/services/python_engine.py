"""
app/services/python_engine.py – Pure-Python fallback bus simulator.

Implements the same contract as the C++ engine (engine-interface.md):
  - Input:  dict matching the JSON schema in §2
  - Output: dict matching the JSON schema in §6

Three strategies from §5:
  none      – UDP-like, show any arriving packet regardless of order
  inorder   – TCP-like, resend until delivered, head-of-line blocking
  selective – Proposed DCCN protocol: checksum, dedup, selective resend

Deterministic: seeded from (seed, bus_id, seq, attempt) so all three
strategies face exactly the same first-attempt network conditions.

One tick = tickSeconds wall-clock seconds (default 5 s).
"""
import math
import random
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

ENGINE_VERSION = "python_engine 1.0"


def run(config: dict) -> dict:
    """
    Run the simulation.

    Parameters
    ----------
    config : dict
        Matches the JSON input schema from engine-interface.md §2.

    Returns
    -------
    dict
        Matches the JSON output schema from engine-interface.md §6.
    """
    cfg = _Config(config)
    sim = _Simulation(cfg)
    return sim.run()


# ---------------------------------------------------------------------------
# Internal configuration container
# ---------------------------------------------------------------------------

@dataclass
class _Link:
    loss: float        # fraction  0–0.60
    delay_ticks: int
    jitter_ticks: int
    corrupt: float     # fraction  0–0.30
    duplicate: float   # fraction  0–0.20
    outage_enabled: bool
    outage_start: int
    outage_end: int


@dataclass
class _BusCfg:
    id: int
    start_tick: int


class _Config:
    def __init__(self, d: dict):
        self.ticks: int         = d["ticks"]
        self.tick_seconds: int  = d.get("tickSeconds", 5)
        self.route_km: float    = d["routeKm"]
        self.seed: int          = d["seed"]
        self.max_age: int       = d.get("maxAge", 5)   # ticks
        self.strategies: list   = d.get("strategies", ["none", "inorder", "selective"])
        self.buses: list        = [_BusCfg(b["id"], b.get("startTick", 0)) for b in d["buses"]]

        lk = d.get("link", {})
        self.link = _Link(
            loss=float(lk.get("loss", 0.0)),
            delay_ticks=int(lk.get("delayTicks", 2)),
            jitter_ticks=int(lk.get("jitterTicks", 3)),
            corrupt=float(lk.get("corrupt", 0.0)),
            duplicate=float(lk.get("duplicate", 0.0)),
            outage_enabled=lk.get("outage", {}).get("enabled", False),
            outage_start=lk.get("outage", {}).get("startTick", 0),
            outage_end=lk.get("outage", {}).get("endTick", 0),
        )


# ---------------------------------------------------------------------------
# Packet arrival event
# ---------------------------------------------------------------------------

@dataclass
class _ArrivalEvent:
    bus_id: int
    seq: int
    sent_tick: int
    arrival_tick: int
    corrupted: bool   # bit-flip detected
    is_duplicate: bool


# ---------------------------------------------------------------------------
# Per-strategy receiver state
# ---------------------------------------------------------------------------

@dataclass
class _NoneState:
    """UDP-like: show latest arrived packet (even out of order)."""
    last_arrival_tick: int = -1   # tick the latest arrival came in
    shown_seq: Optional[int] = None


@dataclass
class _InorderState:
    """TCP-like with head-of-line blocking and retransmit."""
    next_expected: int = 0        # next seq we need before unblocking
    shown_seq: Optional[int] = None
    # resend requests: seq -> earliest tick we may resend again
    pending_resend: dict = field(default_factory=dict)
    # buffer of out-of-order good packets: seq -> arrival_tick
    buffer: dict = field(default_factory=dict)


@dataclass
class _SelectiveState:
    """DCCN selective: checksum, dedup, gap-based selective resend."""
    seen_seqs: set = field(default_factory=set)
    highest_accepted: int = -1
    shown_seq: Optional[int] = None
    # seq -> earliest tick to request a resend
    pending_resend: dict = field(default_factory=dict)
    # seq -> arrival_tick of accepted packet
    accepted_at: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------

class _Simulation:
    def __init__(self, cfg: _Config):
        self.cfg = cfg
        # Arrival event queue keyed by arrival_tick: list of _ArrivalEvent
        self.arrival_queue: dict[int, list[_ArrivalEvent]] = {}

    # ------------------------------------------------------------------ helpers

    def _rng(self, bus_id: int, seq: int, attempt: int, variant: int = 0) -> random.Random:
        """Return a seeded RNG for (seed, bus_id, seq, attempt, variant).

        Using variant to draw multiple independent values from the same
        (bus, seq, attempt) tuple without correlation.
        """
        seed = hash((self.cfg.seed, bus_id, seq, attempt, variant)) & 0xFFFF_FFFF
        rng = random.Random(seed)
        return rng

    def _in_outage(self, tick: int) -> bool:
        lk = self.cfg.link
        return lk.outage_enabled and lk.outage_start <= tick <= lk.outage_end

    # ------------------------------------------------------------------ network

    def _transmit(self, bus_id: int, seq: int, sent_tick: int, attempt: int) -> Optional[_ArrivalEvent]:
        """
        Model one transmission attempt for (bus_id, seq) at sent_tick.
        Returns an _ArrivalEvent or None if lost.

        Uses separate RNGs keyed by variant so that the loss draw,
        corruption draw, duplicate draw, and duplicate delay draw are
        all independent but still deterministic.
        """
        lk = self.cfg.link

        # 1. Lost if in outage or below loss threshold
        if self._in_outage(sent_tick) or self._rng(bus_id, seq, attempt, 0).random() < lk.loss:
            return None

        # 2. Arrival tick = sent_tick + delayTicks + jitter(0..jitterTicks)
        jitter = self._rng(bus_id, seq, attempt, 1).randint(0, lk.jitter_ticks)
        arrival_tick = sent_tick + lk.delay_ticks + jitter

        # 3. Corrupted?
        corrupted = self._rng(bus_id, seq, attempt, 2).random() < lk.corrupt

        # 4. Duplicate?
        is_dup_copy = False  # the second copy has is_duplicate=True
        if not corrupted and self._rng(bus_id, seq, attempt, 3).random() < lk.duplicate:
            dup_delay = self._rng(bus_id, seq, attempt, 4).randint(1, max(1, lk.jitter_ticks))
            dup_arrival = arrival_tick + dup_delay
            if dup_arrival < self.cfg.ticks:
                dup_event = _ArrivalEvent(bus_id, seq, sent_tick, dup_arrival,
                                          corrupted=False, is_duplicate=True)
                self.arrival_queue.setdefault(dup_arrival, []).append(dup_event)

        return _ArrivalEvent(bus_id, seq, sent_tick, arrival_tick,
                             corrupted=corrupted, is_duplicate=False)

    # ------------------------------------------------------------------ main simulation loop

    def run(self) -> dict:
        cfg = self.cfg

        # Pre-generate all first-attempt arrivals
        # Bus sends one packet per tick starting at its start_tick.
        for bus in cfg.buses:
            for seq in range(cfg.ticks - bus.start_tick):
                sent_tick = bus.start_tick + seq
                ev = self._transmit(bus.id, seq, sent_tick, attempt=0)
                if ev is not None:
                    self.arrival_queue.setdefault(ev.arrival_tick, []).append(ev)

        # Per-bus strategy state
        none_states    = {b.id: _NoneState()    for b in cfg.buses}
        inorder_states = {b.id: _InorderState() for b in cfg.buses}
        selective_states = {b.id: _SelectiveState() for b in cfg.buses}

        # Per-bus per-strategy results (shown seq per tick, age per tick)
        shown: dict[int, dict[str, list]] = {
            b.id: {s: [None] * cfg.ticks for s in cfg.strategies} for b in cfg.buses
        }
        age_s: dict[int, dict[str, list]] = {
            b.id: {s: [0.0] * cfg.ticks for s in cfg.strategies} for b in cfg.buses
        }

        # Per-bus packet records for selective strategy
        # seq -> {"seq":, "sentTick":, "arrivalTick":, "status":}
        packet_records: dict[int, dict[int, dict]] = {
            b.id: {} for b in cfg.buses
        }

        # Tick by tick
        for t in range(cfg.ticks):
            arrivals_this_tick = self.arrival_queue.get(t, [])

            for bus in cfg.buses:
                bus_arrivals = [e for e in arrivals_this_tick if e.bus_id == bus.id]

                # -- none strategy --
                if "none" in cfg.strategies:
                    self._tick_none(t, bus, bus_arrivals, none_states[bus.id])

                # -- inorder strategy --
                if "inorder" in cfg.strategies:
                    self._tick_inorder(t, bus, bus_arrivals, inorder_states[bus.id])

                # -- selective strategy --
                if "selective" in cfg.strategies:
                    self._tick_selective(t, bus, bus_arrivals,
                                         selective_states[bus.id],
                                         packet_records[bus.id])

            # Record shown/age for all strategies this tick
            for bus in cfg.buses:
                if "none" in cfg.strategies:
                    s = none_states[bus.id].shown_seq
                    shown[bus.id]["none"][t] = s
                    age_s[bus.id]["none"][t] = self._age(t, s, cfg.tick_seconds, bus.start_tick)

                if "inorder" in cfg.strategies:
                    s = inorder_states[bus.id].shown_seq
                    shown[bus.id]["inorder"][t] = s
                    age_s[bus.id]["inorder"][t] = self._age(t, s, cfg.tick_seconds, bus.start_tick)

                if "selective" in cfg.strategies:
                    s = selective_states[bus.id].shown_seq
                    shown[bus.id]["selective"][t] = s
                    age_s[bus.id]["selective"][t] = self._age(t, s, cfg.tick_seconds, bus.start_tick)

        # Build output
        return self._build_output(shown, age_s, packet_records)

    # ------------------------------------------------------------------ none strategy

    def _tick_none(self, t: int, bus: _BusCfg, arrivals: list[_ArrivalEvent],
                   st: _NoneState):
        """UDP-like: accept any packet that arrives, ignore corrupt packets."""
        for ev in arrivals:
            if ev.corrupted or ev.is_duplicate:
                continue   # none strategy: drop corrupt/dup silently
            # Show this packet if it arrived after the currently shown one
            # (we use arrival tick as tiebreaker so the most recently received wins)
            if st.last_arrival_tick < ev.arrival_tick:
                st.shown_seq = ev.seq
                st.last_arrival_tick = ev.arrival_tick

    # ------------------------------------------------------------------ inorder strategy

    def _tick_inorder(self, t: int, bus: _BusCfg, arrivals: list[_ArrivalEvent],
                      st: _InorderState):
        """TCP-like: retransmit lost/corrupt; head-of-line blocking."""
        lk = self.cfg.link
        timeout = 2 * lk.delay_ticks + 2

        # Accept good arrivals into buffer
        for ev in arrivals:
            if ev.corrupted:
                continue
            if ev.seq not in st.buffer:
                st.buffer[ev.seq] = ev.arrival_tick

        # Drain buffer in order: advance shown if next_expected is buffered
        while st.next_expected in st.buffer:
            st.shown_seq = st.next_expected
            st.next_expected += 1

        # Request resend for next_expected if it has timed out
        missing_seq = st.next_expected
        sent_tick = bus.start_tick + missing_seq
        if missing_seq < (self.cfg.ticks - bus.start_tick) and sent_tick <= t:
            if missing_seq not in st.pending_resend:
                # Initialize timeout timer relative to sent_tick
                st.pending_resend[missing_seq] = sent_tick + timeout

            if t >= st.pending_resend[missing_seq]:
                attempt = getattr(st, '_attempt_counter', {}).get(missing_seq, 1)
                if not hasattr(st, '_attempt_counter'):
                    st._attempt_counter = {}
                ev = self._transmit(bus.id, missing_seq, sent_tick=t, attempt=attempt)
                st._attempt_counter[missing_seq] = attempt + 1
                st.pending_resend[missing_seq] = t + timeout  # next retry window
                if ev is not None and not ev.corrupted:
                    self.arrival_queue.setdefault(ev.arrival_tick, []).append(ev)

    # ------------------------------------------------------------------ selective strategy

    def _tick_selective(self, t: int, bus: _BusCfg, arrivals: list[_ArrivalEvent],
                         st: _SelectiveState, records: dict):
        """DCCN selective: checksum, dedup, selective resend of recent gaps."""
        lk = self.cfg.link
        cfg = self.cfg

        for ev in arrivals:
            # Mark packet as sent if not already recorded
            if ev.seq not in records:
                records[ev.seq] = {
                    "seq": ev.seq,
                    "sentTick": ev.sent_tick,
                    "arrivalTick": None,
                    "status": "lost",
                }

            if ev.is_duplicate:
                if ev.seq in st.seen_seqs:
                    records[ev.seq]["status"] = "duplicate"
                continue

            if ev.corrupted:
                records[ev.seq]["status"] = "corrupted"
                records[ev.seq]["arrivalTick"] = ev.arrival_tick
                continue

            if ev.seq in st.seen_seqs:
                records[ev.seq]["status"] = "duplicate"
                continue

            # Accept packet
            st.seen_seqs.add(ev.seq)
            records[ev.seq]["status"] = "accepted"
            records[ev.seq]["arrivalTick"] = ev.arrival_tick
            st.accepted_at[ev.seq] = ev.arrival_tick

            if ev.seq > st.highest_accepted:
                st.highest_accepted = ev.seq

            # Update shown seq to be the highest accepted so far
            if st.shown_seq is None or ev.seq > st.shown_seq:
                st.shown_seq = ev.seq

        # Selective resend: When a newer packet arrives and an older one is missing,
        # it requests a resend only if the gap is no more than maxAge ticks old.
        if st.highest_accepted >= 0:
            timeout = 2 * lk.delay_ticks + 2
            for seq in range(0, st.highest_accepted):
                if seq in st.seen_seqs:
                    continue   # already have it
                sent_tick = bus.start_tick + seq
                age_in_ticks = t - sent_tick
                if age_in_ticks > cfg.max_age:
                    # Too old – skip
                    if seq not in records:
                        records[seq] = {
                            "seq": seq, "sentTick": sent_tick,
                            "arrivalTick": None, "status": "skipped"
                        }
                    elif records[seq]["status"] == "lost":
                        records[seq]["status"] = "skipped"
                    continue

                # Recent enough – request a resend after timeout from original send
                if seq not in st.pending_resend:
                    st.pending_resend[seq] = sent_tick + timeout
                if t >= st.pending_resend[seq]:
                    attempt = getattr(st, '_attempt_counter', {}).get(seq, 1)
                    if not hasattr(st, '_attempt_counter'):
                        st._attempt_counter = {}
                    ev2 = self._transmit(bus.id, seq, sent_tick=t, attempt=attempt)
                    st._attempt_counter[seq] = attempt + 1
                    st.pending_resend[seq] = t + timeout
                    if ev2 is not None and not ev2.corrupted:
                        self.arrival_queue.setdefault(ev2.arrival_tick, []).append(ev2)

        # Mark all un-arrived, non-skipped packets as lost
        # (happens implicitly via default "lost" in records; finalised in build_output)

    # ------------------------------------------------------------------ helpers

    @staticmethod
    def _age(t: int, shown_seq: Optional[int], tick_seconds: int,
             start_tick: int = 0) -> float:
        """Data age in seconds at tick t.

        From engine-interface.md §6:
            ageS[t] = (t - shown[t]) * tickSeconds  if shown[t] is not null
                    = (t + 1) * tickSeconds          if shown[t] is null

        shown[t] is the SEQUENCE NUMBER of the packet shown at tick t.
        The timestamp (sent tick) of that packet is startTick + shown_seq, so
        the correct age is (t - (startTick + seq)) * tickSeconds.
        When startTick == 0 the two are identical; for staggered buses the
        seq-only formula produced falsely large ages (e.g. 210 s instead of 10 s
        for Bus 2 with startTick=40 at tick 119, shown_seq=77).
        """
        if shown_seq is None:
            return (t + 1) * tick_seconds
        sent_tick = start_tick + shown_seq
        return (t - sent_tick) * tick_seconds

    # ------------------------------------------------------------------ metrics

    def _compute_metrics(self, age_s_list: list[float], shown_list: list,
                          total_sent: int, total_transmissions: int) -> dict:
        """Compute the five metrics from engine-interface.md §7."""
        cfg = self.cfg
        ticks = cfg.ticks
        tick_seconds = cfg.tick_seconds
        route_km = cfg.route_km

        avg_age_s = sum(age_s_list) / ticks if ticks else 0.0
        max_age_s = max(age_s_list) if age_s_list else 0.0

        # errorM: mean(age in ticks) * (1/ticks) * routeKm * 1000
        mean_age_ticks = avg_age_s / tick_seconds if tick_seconds else 0.0
        error_m = mean_age_ticks * (1.0 / ticks) * route_km * 1000 if ticks else 0.0

        # deliveryPct: percent of packets usable by the app (inorder is 100 unless the run ends first)
        shown_seqs = set(s for s in shown_list if s is not None)
        # Total deliverable within simulation timeframe (accounting for delay)
        deliverable = max(1, total_sent - cfg.link.delay_ticks)
        delivery_pct = min(100, round(100 * len(shown_seqs) / deliverable))

        # overhead: total transmissions / ticks
        overhead = round(total_transmissions / ticks, 3) if ticks else 1.0

        return {
            "avgAgeS": round(avg_age_s, 2),
            "maxAgeS": round(max_age_s, 2),
            "errorM": round(error_m, 2),
            "deliveryPct": delivery_pct,
            "overhead": overhead,
        }

    # ------------------------------------------------------------------ output builder

    def _build_output(self,
                      shown: dict[int, dict[str, list]],
                      age_s: dict[int, dict[str, list]],
                      packet_records: dict[int, dict]) -> dict:
        cfg = self.cfg

        results = {}
        packets_out = {}

        for bus in cfg.buses:
            bid = bus.id
            bid_str = str(bid)
            total_sent = cfg.ticks - bus.start_tick
            results[bid_str] = {}

            for strategy in cfg.strategies:
                shown_list = shown[bid][strategy]
                age_list = age_s[bid][strategy]

                # Count total transmissions for overhead:
                # For each packet, 1 (first attempt) + number of resend attempts.
                # Approximate from the records (selective only logs selective resends;
                # for none/inorder we count based on shown delivery).
                if strategy == "selective":
                    recs = packet_records.get(bid, {})
                    # Resends = packets with status "recovered"
                    # (we set status recovered below, but here we have "accepted" for
                    #  packets that were resent – we infer from attempt counter)
                    # Simpler: transmissions = total_sent + number of resend events
                    # We approximate: overhead ≈ 1 + resend_rate
                    resend_count = sum(
                        1 for r in recs.values()
                        if r["status"] in ("accepted", "recovered")
                        and r.get("arrivalTick") is not None
                        and r["arrivalTick"] > r["sentTick"] + cfg.link.delay_ticks + cfg.link.jitter_ticks
                    )
                    total_tx = total_sent + resend_count
                elif strategy == "inorder":
                    # inorder resends everything lost until delivered – harder to count
                    # approximate: overhead ≈ 1 / delivery_pct
                    delivered = len(set(s for s in shown_list if s is not None))
                    total_tx = max(total_sent, int(total_sent * (1.1 if delivered < total_sent else 1.0)))
                else:
                    total_tx = total_sent  # none: no resends

                metrics = self._compute_metrics(age_list, shown_list, total_sent, total_tx)
                results[bid_str][strategy] = {
                    "shown": shown_list,
                    "ageS": [round(a, 2) for a in age_list],
                    "metrics": metrics,
                }

            # Build packet list (from selective records) and mark "recovered"
            recs = packet_records.get(bid, {})
            # Fill any unseen packets as "lost"
            for seq in range(total_sent):
                sent_tick = bus.start_tick + seq
                if seq not in recs:
                    recs[seq] = {"seq": seq, "sentTick": sent_tick,
                                 "arrivalTick": None, "status": "lost"}

            # Mark packets that were eventually accepted after a resend as "recovered"
            if "selective" in cfg.strategies:
                sel_shown_set = set(s for s in shown[bid]["selective"] if s is not None)
                for seq, rec in recs.items():
                    if rec["status"] == "accepted":
                        sent_tick = bus.start_tick + seq
                        min_natural_arrival = sent_tick + cfg.link.delay_ticks
                        if (rec.get("arrivalTick") is not None and
                                rec["arrivalTick"] > min_natural_arrival + cfg.link.jitter_ticks):
                            rec["status"] = "recovered"

            packets_out[bid_str] = [
                {
                    "seq": r["seq"],
                    "sentTick": r["sentTick"],
                    "arrivalTick": r["arrivalTick"],
                    "status": r["status"],
                }
                for r in sorted(recs.values(), key=lambda x: x["seq"])
            ]

        return {
            "version": 1,
            "engine": ENGINE_VERSION,
            "results": results,
            "packets": packets_out,
        }
