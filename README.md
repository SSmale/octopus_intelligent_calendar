# Octopus Intelligent Calendar for Home Assistant

This custom component creates a calendar entity from your Octopus Energy Intelligent Dispatches, allowing you to view charging sessions in Home Assistant's calendar interface.

## Installation

### Method 1: Manual Installation

1. Create the following directory structure in your Home Assistant config folder:
   ```
   config/
   └── custom_components/
       └── octopus_intelligent_calendar/
   ```

2. Place these files in the `octopus_intelligent_calendar` folder:
   - `__init__.py`
   - `calendar.py`
   - `config_flow.py`
   - `manifest.json`
   - `strings.json`

3. Restart Home Assistant

### Method 2: HACS (Future)

This integration is not yet available in HACS, but you can add it as a custom repository.

## Setup

1. Go to **Settings** → **Devices & Services**
2. Click **+ Add Integration**
3. Search for "Octopus Intelligent Calendar"
4. Select your Octopus Energy Intelligent Dispatching binary sensor
   - It should look like: `binary_sensor.octopus_energy_xxxxx_intelligent_dispatching`
5. Click Submit

## Usage

Once configured, you'll have a new calendar entity called `calendar.intelligent_dispatches` that you can:

- View in the Home Assistant Calendar dashboard
- Display using calendar cards in Lovelace
- Use in automations
- Query for charging schedules

### Example Lovelace Card

```yaml
type: calendar
entities:
  - calendar.intelligent_dispatches
```

### Example Automation

```yaml
automation:
  - alias: "Notify when charging starts"
    trigger:
      - platform: calendar
        entity_id: calendar.intelligent_dispatches
        event: start
    action:
      - service: notify.mobile_app
        data:
          message: "EV charging session started"
```

## Features

- 📅 Full calendar integration
- ⚡ Shows charging sessions with kWh details
- 🔋 Displays idle and export sessions
- 📍 Location information
- ⏱️ Duration calculations
- 🔄 Automatic updates when dispatches change
- 📅 Shows both completed and planned dispatches
- 🎯 Automatically removes planned dispatches once they appear in completed list

## Events Display

- **⚡ Charging**: Negative values (energy consumed)
- **🔋 Export**: Positive values (energy exported)
- **⏸️ Idle**: Zero values (no energy transfer)
- **📅 Planned**: Events prefixed with 📅 are planned but not yet completed

## How It Works

The calendar will show:
1. **Completed dispatches** - charging sessions that have already happened
2. **Planned dispatches** - upcoming charging sessions that are scheduled

When a planned dispatch moves to the completed list, it automatically disappears from the planned events to avoid duplicates. This ensures your calendar stays clean and accurate.

## Troubleshooting

### Calendar not showing events

1. Check that your source sensor has the `completed_dispatches` attribute
2. Verify the sensor is updating correctly
3. Check Home Assistant logs for errors: `Settings → System → Logs`

### Entity not found error

Make sure you've selected the correct binary sensor that contains intelligent dispatch data from the Octopus Energy integration.

## Support

This is a custom component. For issues or questions, please check the Home Assistant Community forums or GitHub repository.

## Credits

Created for use with the official Octopus Energy Home Assistant integration.