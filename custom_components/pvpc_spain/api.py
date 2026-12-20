"""API client for PVPC España."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta, timezone
from typing import Any

from aiohttp import ClientError, ClientSession
from homeassistant.util import dt as dt_util

from .models import (
    PVPCHour,
    PVPCDay,
    PVPCResponse,
    Zone,
)


API_URL = (
    "https://api.esios.ree.es/indicators/1001"
)


class PVPCApiError(Exception):
    """PVPC API error."""


class PVPCApi:
    """PVPC API client."""

    def __init__(
        self,
        session: ClientSession,
        token: str,
    ) -> None:
        """Initialize API."""

        self._session = session
        self._token = token

    @property
    def headers(self) -> dict[str, str]:
        """Return request headers."""

        return {
            "Accept": (
                "application/json; "
                "application/vnd.esios-api-v2+json"
            ),
            "Content-Type": "application/json",
            # ESIOS migrated API-key authentication to x-api-key. Keep the
            # legacy Authorization header as a compatibility fallback; ESIOS
            # documents both headers as accepted during/after migration.
            "x-api-key": self._token,
            "Authorization": f"Token token={self._token}",
            "User-Agent": "PVPC-Spain-Home-Assistant/1.2.2",
        }

    async def async_get_prices(
        self,
        zone: Zone,
    ) -> PVPCResponse:
        """Return PVPC prices."""

        payload = await self._download()

        return self._parse(
            payload,
            zone,
        )

    async def _download(self) -> dict[str, Any]:
        """Download API data."""

        try:
            # ESIOS may return a default time window that does not include
            # the complete local day. Request an explicit window around the
            # Home Assistant local date, including yesterday and tomorrow.
            local_start = dt_util.start_of_local_day() - timedelta(days=1)
            local_end = dt_util.start_of_local_day() + timedelta(days=3)
            params = {
                "start_date": local_start.astimezone(timezone.utc).isoformat(timespec="seconds"),
                "end_date": local_end.astimezone(timezone.utc).isoformat(timespec="seconds"),
            }
            async with self._session.get(
                API_URL,
                headers=self.headers,
                params=params,
                timeout=30,
            ) as response:

                if response.status >= 400:
                    # Include ESIOS' diagnostic body, but never log request
                    # headers or the user's private API token.
                    body = (await response.text())[:500]
                    if response.status == 403:
                        detail = (
                            "ESIOS rechazó la autorización (HTTP 403). "
                            "Se han enviado x-api-key y Authorization. "
                            "Comprueba que el token personal sigue activo y "
                            "autorizado. Respuesta: " + body
                        )
                    elif response.status in (401,):
                        detail = "ESIOS no reconoce el token (HTTP 401). " + body
                    else:
                        detail = f"ESIOS HTTP {response.status}: " + body
                    raise PVPCApiError(detail)

                return await response.json()

        except PVPCApiError:
            raise
        except ClientError as err:
            raise PVPCApiError(str(err)) from err

    def _parse(
        self,
        payload: dict[str, Any],
        zone: Zone,
    ) -> PVPCResponse:
        """Parse API response."""

        try:
            values = (
                payload["indicator"]["values"]
            )

        except KeyError as err:
            raise PVPCApiError(
                "Invalid API response format"
            ) from err

        grouped: dict[date, list[PVPCHour]] = defaultdict(list)
        tz = dt_util.now().tzinfo
        today = dt_util.now().date()

        for item in values:
            if item.get("geo_name") != zone.api_name:
                continue
            start_raw = item.get("datetime")
            if not isinstance(start_raw, str):
                continue
            start = dt_util.parse_datetime(start_raw)
            if start is None:
                continue
            if start.tzinfo is None:
                start = start.replace(tzinfo=tz)
            else:
                start = start.astimezone(tz)
            end_raw = item.get("datetime_end")
            end = dt_util.parse_datetime(end_raw) if isinstance(end_raw, str) else None
            if end is None:
                end = start + timedelta(hours=1)
            elif end.tzinfo is None:
                end = end.replace(tzinfo=tz)
            else:
                end = end.astimezone(tz)
            try:
                price = float(item["value"]) / 1000
            except (KeyError, TypeError, ValueError):
                continue
            if price < 0:
                # Negative market prices are valid; retain them.
                pass
            grouped[start.date()].append(PVPCHour(start=start, end=end, price=price))

        if not grouped:
            raise PVPCApiError(
                f"ESIOS returned no usable prices for zone {zone.api_name} "
                f"in the requested date range"
            )

        def make_day(day: date) -> PVPCDay | None:
            hours = grouped.get(day)
            if not hours:
                return None
            return PVPCDay(date=day, zone=zone, hours=sorted(hours, key=lambda hour: hour.start))

        today_data = make_day(today)
        if today_data is None:
            available_dates = ", ".join(day.isoformat() for day in sorted(grouped))
            raise PVPCApiError(
                f"ESIOS returned prices for {zone.api_name}, but none for local "
                f"today ({today.isoformat()}). Available dates: {available_dates}. "
                "The integration will not relabel another date as today."
            )
        tomorrow_data = make_day(today + timedelta(days=1))

        return PVPCResponse(
            today=today_data,
            tomorrow=tomorrow_data,
        )
