"""PVPC billing estimates based on cumulative grid-import energy readings."""
from __future__ import annotations

from datetime import datetime, timedelta
import calendar
from typing import Any

from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (CONF_BILLING_DAY, CONF_CONSUMPTION_ENTITY, CONF_METER_RENT, CONF_POWER_P1, CONF_POWER_P2)

STORAGE_VERSION = 1

class BillingTracker:
    """Persist cumulative meter samples and estimated billing totals."""
    def __init__(self, hass, entry):
        self.hass = hass
        self.entry = entry
        self.store = Store(hass, STORAGE_VERSION, f"pvpc_spain_billing_{entry.entry_id}")
        self.samples: list[dict[str, Any]] = []
        self.last_value: float | None = None
        self.last_unit: str | None = None
        self.energy_cost = 0.0
        self.period_kwh = 0.0
        self.last_interval_kwh = 0.0
        self.last_interval_cost = 0.0
        self.last_reading: str | None = None
        self.period_key: str | None = None
        self._loaded = False

    async def async_load(self):
        data = await self.store.async_load() or {}
        self.samples = data.get("samples", [])[-10000:]
        self.last_value = data.get("last_value")
        self.last_unit = data.get("last_unit")
        self.energy_cost = float(data.get("energy_cost", 0.0))
        self.period_kwh = float(data.get("period_kwh", 0.0))
        self.last_reading = data.get("last_reading")
        self.period_key = data.get("period_key")
        self._loaded = True

    def _billing_start(self, now):
        day = int(self.entry.options.get(CONF_BILLING_DAY, self.entry.data.get(CONF_BILLING_DAY, 1)))
        year, month = now.year, now.month
        if now.day < day:
            previous = now.replace(day=1) - timedelta(days=1)
            year, month = previous.year, previous.month
        actual_day = min(day, calendar.monthrange(year, month)[1])
        return now.replace(year=year, month=month, day=actual_day, hour=0, minute=0, second=0, microsecond=0)

    async def async_update(self, price_data):
        if not self._loaded:
            await self.async_load()
        entity = self.entry.options.get(CONF_CONSUMPTION_ENTITY, self.entry.data.get(CONF_CONSUMPTION_ENTITY))
        state = self.hass.states.get(entity) if entity else None
        self.last_interval_kwh = 0.0
        self.last_interval_cost = 0.0
        now = dt_util.now()
        period_key = self._billing_start(now).date().isoformat()
        if self.period_key != period_key:
            self.energy_cost = 0.0
            self.period_kwh = 0.0
            self.period_key = period_key
        if state and state.state not in ("unknown", "unavailable", "none"):
            try:
                value = float(state.state)
                unit = state.attributes.get("unit_of_measurement")
                value_kwh = value / 1000 if unit == "Wh" else value
                if value_kwh >= 0:
                    if self.last_value is not None and unit == self.last_unit and value_kwh >= self.last_value:
                        delta = value_kwh - self.last_value
                        # Discard implausible jumps; do not turn resets into negative consumption.
                        if delta <= 100:
                            self.last_interval_kwh = delta
                            current = price_data.today.current_hour
                            if current is None:
                                current = price_data.next_hour
                            if current is not None:
                                self.last_interval_cost = delta * current.price
                                self.energy_cost += self.last_interval_cost
                                self.period_kwh += delta
                    self.last_value = value_kwh
                    self.last_unit = unit
                    self.last_reading = now.isoformat()
                    self.samples.append({"time": now.isoformat(), "kwh": value_kwh})
                    self.samples = self.samples[-10000:]
            except (TypeError, ValueError):
                pass
        await self.store.async_save({"samples": self.samples, "last_value": self.last_value, "last_unit": self.last_unit, "energy_cost": self.energy_cost, "period_kwh": self.period_kwh, "last_reading": self.last_reading, "period_key": self.period_key})

    @property
    def power_cost(self):
        now = dt_util.now()
        start = self._billing_start(now)
        days = max(0, (now.date() - start.date()).days)
        p1 = float(self.entry.options.get(CONF_POWER_P1, self.entry.data.get(CONF_POWER_P1, 0)))
        p2 = float(self.entry.options.get(CONF_POWER_P2, self.entry.data.get(CONF_POWER_P2, 0)))
        # Reference rates transcribed from the user's invoice; not a live tariff feed.
        fixed = (p1 * 27.704413 + p2 * 0.725423 + max(p1, p2) * 3.113) * days / 365
        return fixed

    @property
    def meter_rent(self):
        now = dt_util.now(); start = self._billing_start(now)
        days = max(0, (now.date() - start.date()).days)
        daily = float(self.entry.options.get(CONF_METER_RENT, self.entry.data.get(CONF_METER_RENT, 0)))
        return daily * days

    @property
    def total_estimate(self):
        # Invoice reference rates only. Tax rates and social-bonus amount can change by date/regulation.
        now = dt_util.now(); start = self._billing_start(now); days = max(1, (now.date() - start.date()).days)
        subtotal = self.energy_cost + self.power_cost + (0.77 / 31 * days)
        electricity_tax = subtotal * 0.0511269632
        base_vat = subtotal + electricity_tax + self.meter_rent
        return base_vat * 1.21
