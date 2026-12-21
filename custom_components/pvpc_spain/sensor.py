"""PVPC sensors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceEntryType
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
)

from . import PVPCConfigEntry
from . import calculator
from .const import DOMAIN
from .coordinator import PVPCCoordinator
from .models import PVPCResponse


@dataclass(frozen=True, kw_only=True)
class PVPCSensorDescription(SensorEntityDescription):
    """Describe a PVPC sensor."""

    value_fn: Callable[[PVPCResponse], Any]


SENSORS: tuple[PVPCSensorDescription, ...] = (

    PVPCSensorDescription(
        key="current_price",
        name="Precio actual",
        icon="mdi:flash",
        value_fn=calculator.current_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="next_price",
        name="Precio siguiente hora",
        icon="mdi:clock-fast",
        value_fn=calculator.next_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="minimum_price",
        name="Precio mínimo",
        icon="mdi:arrow-down",
        value_fn=calculator.minimum_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="maximum_price",
        name="Precio máximo",
        icon="mdi:arrow-up",
        value_fn=calculator.maximum_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="average_price",
        name="Precio medio",
        icon="mdi:chart-line",
        value_fn=calculator.average_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="cheapest_hour",
        name="Hora más barata",
        icon="mdi:clock-outline",
        value_fn=calculator.cheapest_hour,
    ),

    PVPCSensorDescription(
        key="cheapest_three_hours_today_07_23",
        name="Mejores 3 horas hoy (07:00–23:00)",
        icon="mdi:clock-check-outline",
        value_fn=calculator.cheapest_three_hours_today,
    ),

    PVPCSensorDescription(
        key="expensive_hour",
        name="Hora más cara",
        icon="mdi:clock-alert",
        value_fn=calculator.expensive_hour,
    ),

    PVPCSensorDescription(
        key="remaining_average",
        name="Precio medio restante",
        icon="mdi:chart-timeline",
        value_fn=calculator.remaining_average,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="remaining_hours",
        name="Horas restantes",
        icon="mdi:timer-outline",
        value_fn=calculator.remaining_hours,
    ),

    PVPCSensorDescription(
        key="price_class",
        name="Clasificación del precio",
        icon="mdi:information-outline",
        value_fn=calculator.price_class,
        device_class=SensorDeviceClass.ENUM,
        options=(
            "Muy barato",
            "Barato",
            "Normal",
            "Caro",
            "Muy caro",
        ),
    ),

    PVPCSensorDescription(
        key="zone",
        name="Zona",
        icon="mdi:map-marker",
        value_fn=lambda data: data.today.zone.api_name,
        device_class=SensorDeviceClass.ENUM,
        options=(
            "Península",
            "Canarias",
            "Baleares",
            "Ceuta",
            "Melilla",
        ),
    ),

    PVPCSensorDescription(
        key="tariff_period",
        name="Tramo tarifario",
        icon="mdi:calendar-clock",
        value_fn=calculator.tariff_period,
        device_class=SensorDeviceClass.ENUM,
        options=(
            "Valle",
            "Llano",
            "Punta",
        ),
    ),

    PVPCSensorDescription(
        key="current_rank",
        name="Ranking hora actual",
        icon="mdi:sort-numeric-ascending",
        value_fn=calculator.current_rank,
    ),

    PVPCSensorDescription(
        key="difference_from_average",
        name="Diferencia respecto a la media",
        icon="mdi:percent",
        value_fn=calculator.difference_from_average,
        native_unit_of_measurement="%",
        suggested_display_precision=1,
    ),

    PVPCSensorDescription(
        key="tomorrow_minimum",
        name="Precio mañana mínimo",
        icon="mdi:arrow-down",
        value_fn=calculator.tomorrow_minimum,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="tomorrow_maximum",
        name="Precio mañana máximo",
        icon="mdi:arrow-up",
        value_fn=calculator.tomorrow_maximum,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="today_prices",
        name="Precio hoy",
        icon="mdi:chart-line",
        value_fn=calculator.today_current_price,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="tomorrow_prices",
        name="Precio mañana",
        icon="mdi:chart-line",
        value_fn=calculator.tomorrow_average,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="tomorrow_average",
        name="Precio mañana medio",
        icon="mdi:chart-line",
        value_fn=calculator.tomorrow_average,
        native_unit_of_measurement="€/kWh",
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
    ),

    PVPCSensorDescription(
        key="tomorrow_cheapest_hour",
        name="Hora más barata mañana",
        icon="mdi:clock-outline",
        value_fn=calculator.tomorrow_cheapest_hour,
    ),

    PVPCSensorDescription(
        key="cheapest_three_hours_tomorrow_07_23",
        name="Mejores 3 horas mañana (07:00–23:00)",
        icon="mdi:clock-check-outline",
        value_fn=calculator.cheapest_three_hours_tomorrow,
    ),

    PVPCSensorDescription(
        key="tomorrow_expensive_hour",
        name="Hora más cara mañana",
        icon="mdi:clock-alert",
        value_fn=calculator.tomorrow_expensive_hour,
    ),
)


BILLING_SENSORS = (
    ("period_consumption", "Consumo del periodo", "kWh", "mdi:counter"),
    ("energy_cost", "Coste energía acumulado", "€", "mdi:currency-eur"),
    ("power_cost", "Coste potencia acumulado", "€", "mdi:flash"),
    ("meter_rent_cost", "Alquiler contador acumulado", "€", "mdi:gauge"),
    ("bill_estimate", "Estimación factura", "€", "mdi:receipt-text"),
)


async def async_setup_entry(
    hass,
    entry: PVPCConfigEntry,
    async_add_entities,
) -> None:
    """Set up PVPC sensors."""

    coordinator: PVPCCoordinator = entry.runtime_data

    async_add_entities(
        [
            PVPCSensor(
                coordinator,
                description,
            )
            for description in SENSORS
        ] + [
            PVPCBillingSensor(coordinator, key, name, unit, icon)
            for key, name, unit, icon in BILLING_SENSORS
        ],
        update_before_add=True,
    )


class PVPCSensor(
    CoordinatorEntity[PVPCCoordinator],
    SensorEntity,
):
    """Representation of a PVPC sensor."""

    entity_description: PVPCSensorDescription

    def __init__(
        self,
        coordinator: PVPCCoordinator,
        description: PVPCSensorDescription,
    ) -> None:
        """Initialize sensor."""

        super().__init__(coordinator)

        self.entity_description = description

        self._attr_unique_id = (
            f"{coordinator.config_entry.entry_id}_"
            f"{description.key}"
        )

        self._attr_has_entity_name = True

    @property
    def device_info(self) -> DeviceInfo:
        """Return device information."""

        return DeviceInfo(
            identifiers={
                (DOMAIN, "pvpc")
            },
            name="PVPC España",
            manufacturer="PVPC España",
            model="Precio Voluntario para el Pequeño Consumidor",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> Any:
        """Return sensor value, with an explicit unpublished state for tomorrow."""

        key = self.entity_description.key
        is_tomorrow = key.startswith("tomorrow_") or key == "cheapest_three_hours_tomorrow_07_23"
        value = self.entity_description.value_fn(self.coordinator.data)
        if is_tomorrow and self.coordinator.data.tomorrow is None:
            return "Precio sin publicar"
        return value

    @property
    def native_unit_of_measurement(self):
        """Hide numeric units while tomorrow's prices are unpublished."""
        key = self.entity_description.key
        is_tomorrow = key.startswith("tomorrow_") or key == "cheapest_three_hours_tomorrow_07_23"
        if is_tomorrow and self.coordinator.data.tomorrow is None:
            return None
        return self.entity_description.native_unit_of_measurement

    @property
    def state_class(self):
        """Expose measurement state class only when a numeric value exists."""
        key = self.entity_description.key
        is_tomorrow = key.startswith("tomorrow_") or key == "cheapest_three_hours_tomorrow_07_23"
        if is_tomorrow and self.coordinator.data.tomorrow is None:
            return None
        return self.entity_description.state_class

    @property
    def suggested_display_precision(self):
        """Avoid numeric precision metadata for unpublished text states."""
        key = self.entity_description.key
        is_tomorrow = key.startswith("tomorrow_") or key == "cheapest_three_hours_tomorrow_07_23"
        if is_tomorrow and self.coordinator.data.tomorrow is None:
            return None
        return self.entity_description.suggested_display_precision

    @property
    def extra_state_attributes(
        self,
    ) -> dict[str, Any] | None:
        """Return extra state attributes."""

        if self.entity_description.key == "current_price":
            return calculator.get_price_summary(
                self.coordinator.data
            )

        if self.entity_description.key == "today_prices":
            return {
                "prices": calculator.get_today_prices(
                    self.coordinator.data
                )
            }

        if self.entity_description.key == "tomorrow_prices":
            return {
                "prices": calculator.get_tomorrow_prices(
                    self.coordinator.data
                )
            }

        return None


class PVPCBillingSensor(CoordinatorEntity[PVPCCoordinator], SensorEntity):
    """Billing estimate sensor."""

    def __init__(self, coordinator, key, name, unit, icon):
        super().__init__(coordinator)
        self._key = key
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        self._attr_has_entity_name = True
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._attr_suggested_display_precision = 2
        self._attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        tracker = self.coordinator.billing
        return {
            "period_consumption": tracker.period_kwh,
            "energy_cost": tracker.energy_cost,
            "power_cost": tracker.power_cost,
            "meter_rent_cost": tracker.meter_rent,
            "bill_estimate": tracker.total_estimate,
        }[self._key]

    @property
    def extra_state_attributes(self):
        return {
            "billing_day": self.coordinator.config_entry.options.get("billing_day", self.coordinator.config_entry.data.get("billing_day", 1)),
            "last_meter_reading": self.coordinator.billing.last_reading,
            "last_interval_consumption_kwh": self.coordinator.billing.last_interval_kwh,
            "last_interval_cost_eur": self.coordinator.billing.last_interval_cost,
            "note": "Estimación orientativa; el coste horario se aproxima con el precio vigente al tomar cada lectura.",
        }
