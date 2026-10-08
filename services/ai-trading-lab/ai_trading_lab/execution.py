from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from .config import Settings
from .domain import Bar, Direction, ExecutionReceipt, TradePlan, utc_now
from .market import MT5Session
from .memory import MemoryStore


class PaperBroker:
    mode = "paper"

    def __init__(self, memory: MemoryStore) -> None:
        self.memory = memory

    def process_bar(self, symbol: str, bar: Bar) -> list[str]:
        closed: list[str] = []
        for trade in self.memory.open_trades(self.mode):
            if trade["symbol"] != symbol:
                continue
            opened_at = datetime.fromisoformat(trade["opened_at"])
            # Only complete candles that started after the simulated fill may
            # settle a paper position. This avoids using pre-entry extremes.
            if bar.time <= opened_at:
                continue
            direction = Direction(int(trade["direction"]))
            stop = float(trade["stop_loss"])
            target = float(trade["take_profit"])
            if direction is Direction.LONG:
                stop_hit = bar.low <= stop
                target_hit = bar.high >= target
            else:
                stop_hit = bar.high >= stop
                target_hit = bar.low <= target
            if not stop_hit and not target_hit:
                continue
            # Conservative ordering when both levels occur inside one candle.
            if stop_hit:
                exit_price = stop
                result_r = -1.0
            else:
                exit_price = target
                stop_distance = abs(float(trade["entry"]) - stop)
                result_r = abs(target - float(trade["entry"])) / stop_distance
            pnl = result_r * float(trade["risk_amount"])
            self.memory.close_trade(
                trade["decision_id"],
                exit_price=exit_price,
                pnl=pnl,
                r_multiple=result_r,
                closed_at=bar.time,
            )
            self.memory.event(
                "paper_trade_closed",
                f"{symbol} {result_r:+.3f}R",
                payload={"decision_id": trade["decision_id"], "pnl": pnl},
            )
            closed.append(str(trade["decision_id"]))
        return closed

    def place(self, plan: TradePlan) -> ExecutionReceipt:
        if self.memory.trade_exists(plan.decision_id):
            return ExecutionReceipt(
                True, self.mode, plan.decision_id, None, "idempotent_existing_trade"
            )
        ticket = f"paper-{plan.decision_id}"
        self.memory.open_trade(self.mode, plan, ticket)
        self.memory.event(
            "paper_trade_opened",
            f"{plan.symbol} {plan.direction.name} {plan.volume}",
            payload={"decision_id": plan.decision_id, "ticket": ticket},
        )
        return ExecutionReceipt(True, self.mode, plan.decision_id, ticket, "paper_fill")


class MT5DemoBroker:
    mode = "demo_auto"

    def __init__(
        self, session: MT5Session, settings: Settings, memory: MemoryStore
    ) -> None:
        self.session = session
        self.settings = settings
        self.memory = memory

    def preflight(self) -> tuple[bool, str]:
        account = self.session.account_snapshot()
        if not account.is_demo:
            return False, "real_accounts_are_not_supported"
        if self.settings.kill_file.exists():
            return False, "kill_switch_active"
        if not self.settings.arm_file.exists():
            return False, "demo_not_armed"
        expected_token = f"DEMO_AUTO:{account.login}"
        try:
            token = self.settings.arm_file.read_text(encoding="ascii").strip()
        except OSError:
            return False, "demo_arm_file_unreadable"
        if token != expected_token:
            return False, "demo_arm_token_mismatch"
        if not account.trade_allowed:
            return False, "account_algorithmic_trading_disabled"
        if not account.terminal_trade_allowed:
            return False, "terminal_autotrading_disabled"
        foreign = self.session.foreign_exposure()
        if self.settings.require_clean_account and foreign:
            return False, f"foreign_exposure_present:{len(foreign)}"
        return True, "ready"

    def _existing_ticket(self, decision_id: str) -> str | None:
        marker = f"ATL:{decision_id[:20]}"
        for item in (*self.session.own_positions(), *self.session.own_orders()):
            if str(getattr(item, "comment", "")) == marker:
                return str(item.ticket)
        return None

    def place(self, plan: TradePlan) -> ExecutionReceipt:
        ready, reason = self.preflight()
        if not ready:
            return ExecutionReceipt(False, self.mode, plan.decision_id, None, reason)
        existing = self._existing_ticket(plan.decision_id)
        if existing or self.memory.trade_exists(plan.decision_id):
            return ExecutionReceipt(
                True,
                self.mode,
                plan.decision_id,
                existing,
                "idempotent_existing_trade",
            )

        mt5 = self.session.mt5
        marker = f"ATL:{plan.decision_id[:20]}"
        order_type = mt5.ORDER_TYPE_BUY if plan.direction is Direction.LONG else mt5.ORDER_TYPE_SELL
        base_request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "magic": self.settings.magic,
            "symbol": plan.symbol,
            "volume": plan.volume,
            "type": order_type,
            "price": plan.entry,
            "sl": plan.stop_loss,
            "tp": plan.take_profit,
            "deviation": 30,
            "type_time": mt5.ORDER_TIME_GTC,
            "comment": marker,
        }
        check = None
        request = None
        for filling in (
            mt5.ORDER_FILLING_IOC,
            mt5.ORDER_FILLING_FOK,
            mt5.ORDER_FILLING_RETURN,
        ):
            candidate = {**base_request, "type_filling": filling}
            candidate_check = mt5.order_check(candidate)
            if candidate_check is not None and int(candidate_check.retcode) == 0:
                check = candidate_check
                request = candidate
                break
        if check is None or request is None:
            message = "order_check_failed"
            if check is not None:
                message += f":{check.retcode}:{check.comment}"
            return ExecutionReceipt(False, self.mode, plan.decision_id, None, message)

        result = mt5.order_send(request)
        if result is None:
            return ExecutionReceipt(
                False,
                self.mode,
                plan.decision_id,
                None,
                f"order_send_none:{mt5.last_error()}",
            )
        accepted_codes = {
            mt5.TRADE_RETCODE_DONE,
            mt5.TRADE_RETCODE_PLACED,
            mt5.TRADE_RETCODE_DONE_PARTIAL,
        }
        accepted = int(result.retcode) in accepted_codes
        ticket_value = int(result.order or result.deal or 0)
        ticket = str(ticket_value) if ticket_value else None
        raw = {
            "retcode": int(result.retcode),
            "deal": int(result.deal),
            "order": int(result.order),
            "volume": float(result.volume),
            "price": float(result.price),
            "comment": str(result.comment),
        }
        if accepted:
            self.memory.open_trade(self.mode, plan, ticket)
            self.memory.event(
                "demo_trade_opened",
                f"{plan.symbol} {plan.direction.name} {plan.volume}",
                payload={"decision_id": plan.decision_id, **raw},
            )
        else:
            self.memory.event(
                "demo_order_rejected",
                str(result.comment),
                level="WARNING",
                payload={"decision_id": plan.decision_id, **raw},
            )
        return ExecutionReceipt(
            accepted,
            self.mode,
            plan.decision_id,
            ticket,
            str(result.comment),
            raw,
        )

    def sync_closed_trades(self) -> int:
        mt5 = self.session.mt5
        open_rows = self.memory.open_trades(self.mode)
        if not open_rows:
            return 0
        current_comments = {
            str(getattr(item, "comment", "")) for item in self.session.own_positions()
        }
        earliest = min(datetime.fromisoformat(row["opened_at"]) for row in open_rows)
        deals = mt5.history_deals_get(earliest - timedelta(minutes=5), utc_now()) or ()
        synced = 0
        for row in open_rows:
            marker = f"ATL:{str(row['decision_id'])[:20]}"
            if marker in current_comments:
                continue
            matching = [
                deal
                for deal in deals
                if int(getattr(deal, "magic", 0)) == self.settings.magic
                and str(getattr(deal, "comment", "")) == marker
            ]
            exits = [
                deal
                for deal in matching
                if int(getattr(deal, "entry", -1))
                in {int(mt5.DEAL_ENTRY_OUT), int(mt5.DEAL_ENTRY_OUT_BY)}
            ]
            if not exits:
                continue
            pnl = sum(
                float(deal.profit) + float(deal.swap) + float(deal.commission)
                for deal in exits
            )
            exit_deal = max(exits, key=lambda item: int(item.time_msc))
            risk_amount = float(row["risk_amount"])
            self.memory.close_trade(
                str(row["decision_id"]),
                exit_price=float(exit_deal.price),
                pnl=pnl,
                r_multiple=pnl / risk_amount if risk_amount > 0 else 0.0,
                closed_at=datetime.fromtimestamp(int(exit_deal.time), tz=timezone.utc),
            )
            synced += 1
        return synced

