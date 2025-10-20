"""
Calendar Platform for Octopus Energy Intelligent Dispatches
Place this file in: custom_components/octopus_intelligent_calendar/calendar.py
"""
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util
import logging

_LOGGER = logging.getLogger(__name__)

DOMAIN = "octopus_intelligent_calendar"

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Octopus Intelligent Calendar."""
    source_entity = config_entry.data.get("source_entity")
    async_add_entities([OctopusIntelligentCalendar(hass, source_entity, config_entry)], True)


class OctopusIntelligentCalendar(CalendarEntity):
    """Representation of an Octopus Intelligent Calendar."""

    _attr_has_entity_name = True

    def __init__(self, hass: HomeAssistant, source_entity: str, config_entry: ConfigEntry) -> None:
        """Initialize the calendar."""
        self._hass = hass
        self._source_entity = source_entity
        self._config_entry = config_entry
        self._events: list[CalendarEvent] = []
        self._attr_name = "Intelligent Dispatches"
        self._attr_unique_id = f"{source_entity}_calendar"
        self._event = None

    async def async_added_to_hass(self) -> None:
        """When entity is added to hass."""
        await super().async_added_to_hass()
        
        @callback
        def _update_events(event):
            """Update events when source entity changes."""
            self._update_events_from_sensor()
            self.async_write_ha_state()
        
        # Track changes to the source sensor
        self.async_on_remove(
            async_track_state_change_event(
                self._hass, [self._source_entity], _update_events
            )
        )
        
        # Initial update
        self._update_events_from_sensor()

    @callback
    def _update_events_from_sensor(self) -> None:
        """Update events from the source sensor."""
        state = self._hass.states.get(self._source_entity)
        if state is None:
            _LOGGER.warning("Source entity %s not found", self._source_entity)
            return

        completed_dispatches = state.attributes.get("completed_dispatches", [])
        planned_dispatches = state.attributes.get("planned_dispatches", [])
        
        # Create a set of completed dispatch identifiers (start time + end time)
        completed_ids = set()
        for dispatch in completed_dispatches:
            start = dispatch.get("start")
            end = dispatch.get("end")
            if start and end:
                # Create unique identifier from start and end times
                dispatch_id = f"{start}_{end}"
                completed_ids.add(dispatch_id)
        
        self._events = []
        
        # Process completed dispatches
        for dispatch in completed_dispatches:
            event = self._create_event_from_dispatch(dispatch, is_planned=False)
            if event:
                self._events.append(event)
        
        # Process planned dispatches (only if not already in completed)
        for dispatch in planned_dispatches:
            start = dispatch.get("start")
            end = dispatch.get("end")
            if start and end:
                dispatch_id = f"{start}_{end}"
                # Only add if not in completed list
                if dispatch_id not in completed_ids:
                    event = self._create_event_from_dispatch(dispatch, is_planned=True)
                    if event:
                        self._events.append(event)

        # Sort events by start time
        self._events.sort(key=lambda x: x.start)
        
        # Update the current/next event
        self._update_current_event()

    def _create_event_from_dispatch(self, dispatch: dict, is_planned: bool = False) -> CalendarEvent | None:
        """Create a calendar event from a dispatch."""
        try:
            start = dispatch.get("start")
            end = dispatch.get("end")
            charge_kwh = dispatch.get("charge_in_kwh", 0)
            location = dispatch.get("location", "UNKNOWN")
            source = dispatch.get("source")
            
            if not start or not end:
                return None
            
            # Handle datetime objects directly (they're already parsed)
            if not isinstance(start, datetime):
                start = datetime.fromisoformat(str(start))
            if not isinstance(end, datetime):
                end = datetime.fromisoformat(str(end))
            
            # Ensure timezone awareness
            if start.tzinfo is None:
                start = dt_util.as_local(start)
            if end.tzinfo is None:
                end = dt_util.as_local(end)
            
            # Create event summary with planned indicator
            status_prefix = "📅 " if is_planned else ""
            
            if charge_kwh < 0:
                summary = f"{status_prefix}⚡ Charging: {abs(charge_kwh):.2f} kWh"
                description = f"{'Planned ' if is_planned else ''}Charging Session\n\nEnergy: {abs(charge_kwh):.2f} kWh\nLocation: {location}"
            elif charge_kwh > 0:
                summary = f"{status_prefix}🔋 Export: {charge_kwh:.2f} kWh"
                description = f"{'Planned ' if is_planned else ''}Export Session\n\nEnergy: {charge_kwh:.2f} kWh\nLocation: {location}"
            else:
                summary = f"{status_prefix}⏸️ Idle"
                description = f"{'Planned ' if is_planned else ''}Idle Period\n\nLocation: {location}"
            
            if source:
                description += f"\nSource: {source}"
            
            # Calculate duration
            duration = end - start
            hours = duration.total_seconds() / 3600
            description += f"\nDuration: {hours:.1f} hours"
            
            if is_planned:
                description += f"\n\nStatus: Planned (not yet completed)"
            
            return CalendarEvent(
                start=start,
                end=end,
                summary=summary,
                description=description,
            )
        except Exception as e:
            _LOGGER.error("Error processing dispatch: %s - %s", e, dispatch)
            return None

    @callback
    def _update_current_event(self) -> None:
        """Update the current or next event."""
        now = dt_util.now()
        
        # First check if there's an ongoing event
        for event in self._events:
            if event.start <= now < event.end:
                self._event = event
                return
        
        # Otherwise, find the next upcoming event
        upcoming = [e for e in self._events if e.start > now]
        self._event = upcoming[0] if upcoming else None

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming event."""
        return self._event

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return calendar events within a datetime range."""
        return [
            event
            for event in self._events
            if event.start < end_date and event.end > start_date
        ]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        now = dt_util.now()
        completed = sum(1 for e in self._events if "Planned" not in e.description)
        planned = sum(1 for e in self._events if "Planned" in e.description)
        upcoming = sum(1 for e in self._events if e.start > now)
        
        return {
            "total_events": len(self._events),
            "completed_events": completed,
            "planned_events": planned,
            "upcoming_events": upcoming,
            "source_entity": self._source_entity,
        }