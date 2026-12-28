"""RoboVac L35 Hybrid+ (T2182)"""
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.components.vacuum import VacuumEntityFeature

from ..json_sensor import JsonSensor
from .base import RoboVacEntityFeature, RobovacCommand, RobovacModelDetails


class T2182(RobovacModelDetails):
    # Native entities for area, time, volume, DND, BoostIQ and fan speed
    expose_dps_entities = True
    # Vacuum entity icon while in the error state
    error_icon = "mdi:robot-vacuum-alert"

    # Values packed inside the base64 JSON datapoints (read by json_sensor.py)
    json_sensors = (
        JsonSensor(
            "status", "Status", "15", (),
            icon="mdi:robot-vacuum",
            value_names={
                "completed": "Completed",
                "Recharge": "Returning to Dock",
                "standby": "Standby",
            },
        ),
        JsonSensor(
            "dps_122", "DPS 122", "122", (), diagnostic=True, enabled_default=False
        ),
        JsonSensor(
            "voltage", "Battery voltage", "115", ("hardware", "voltage"),
            unit="V",
            device_class=SensorDeviceClass.VOLTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            diagnostic=True,
        ),
        JsonSensor(
            "total_time", "Total cleaning time", "114", ("value", "type=AllTime", "value"),
            unit="s",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.TOTAL_INCREASING,
            diagnostic=True,
        ),
        JsonSensor(
            "total_area", "Total cleaning area", "114", ("value", "type=AllArea", "value"),
            unit="m²",
            device_class=SensorDeviceClass.AREA,
            state_class=SensorStateClass.TOTAL_INCREASING,
            diagnostic=True,
        ),
        JsonSensor(
            "clean_count", "Clean count", "114", ("value", "type=CleanCount", "value"),
            state_class=SensorStateClass.TOTAL_INCREASING,
            diagnostic=True,
        ),
        JsonSensor(
            "water_mode", "Water level", "112", ("value", "mode=waterMode", "level"),
            device_class=SensorDeviceClass.ENUM,
            options=("Dry", "Low", "Medium", "High"),
            icons={
                "Dry": "mdi:water-off",
                "Low": "mdi:water-minus",
                "Medium": "mdi:water",
                "High": "mdi:water-plus",
            },
        ),
        JsonSensor(
            "clean_level", "Clean level", "112", ("value", "mode=cleanLevel", "level"),
        ),
        JsonSensor(
            "clean_mode", "Clean mode", "112", ("value", "mode=cleanMode", "level"),
        ),
        JsonSensor(
            "box_type", "Box type", "112", ("value", "mode=BoxType", "level"),
            diagnostic=True,
        ),
        JsonSensor(
            "dock_type", "Dock type", "112", ("value", "mode=DockType", "level"),
            diagnostic=True,
        ),
        JsonSensor(
            "collect_mode", "Auto empty", "112", ("value", "mode=CollectMode", "level"),
            device_class=SensorDeviceClass.ENUM,
            options=("Off", "Every clean", "Every other clean", "Every 3rd clean"),
            value_names={
                "0": "Off",
                "1": "Every clean",
                "2": "Every other clean",
                "3": "Every 3rd clean",
            },
        ),
        JsonSensor(
            "filter_remaining", "Filter remaining", "116", ("consumable", "duration", "FM"),
            unit="h",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.MEASUREMENT,
            diagnostic=True,
            life_hours=200,
        ),
        JsonSensor(
            "rolling_brush_remaining", "Rolling brush remaining", "116", ("consumable", "duration", "RB"),
            unit="h",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.MEASUREMENT,
            diagnostic=True,
            life_hours=250,
        ),
        JsonSensor(
            "side_brush_remaining", "Side brush remaining", "116", ("consumable", "duration", "SB"),
            unit="h",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.MEASUREMENT,
            diagnostic=True,
            life_hours=250,
        ),
        JsonSensor(
            "sensor_remaining", "Sensor remaining", "116", ("consumable", "duration", "SS"),
            unit="h",
            device_class=SensorDeviceClass.DURATION,
            state_class=SensorStateClass.MEASUREMENT,
            diagnostic=True,
            life_hours=35,
        ),
    )

        # On/off values from the same datapoints (read by binary_sensor.py)
    json_binary_sensors = (
        JsonSensor("auto_uvc", "Auto UV", "112", ("value", "mode=autoUVC", "level")),
        JsonSensor("multi_maps", "Multi maps", "117", ("MultiMaps",)),
        JsonSensor("uvc", "UV light", "113", ("value", "mode=UVC", "switch")),
        JsonSensor(
            "child_lock", "Child lock", "113", ("value", "mode=childSwitch", "switch"),
            lock=True,
        ),
        JsonSensor("ui_led", "UI LED", "113", ("value", "mode=UILED", "switch")),
        JsonSensor("laser_avoidance", "Laser avoidance", "113", ("value", "mode=laserAvoidance", "switch")),
        JsonSensor("collect", "Collect switch", "113", ("value", "mode=collectSwitch", "switch")),
    )

    fan_speed_icons = {
        "Quiet": "mdi:fan-speed-1",
        "Standard": "mdi:fan-speed-2",
        "Turbo": "mdi:fan-speed-3",
        "Max": "mdi:fan-plus",
    }

    homeassistant_features = (
         VacuumEntityFeature.CLEAN_AREA
        | VacuumEntityFeature.CLEAN_SPOT
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.LOCATE
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.SEND_COMMAND
        | VacuumEntityFeature.START
        | VacuumEntityFeature.STATE
        | VacuumEntityFeature.STOP
        | VacuumEntityFeature.MAP
    )
    robovac_features = (
        RoboVacEntityFeature.CLEANING_TIME
        | RoboVacEntityFeature.CLEANING_AREA
        | RoboVacEntityFeature.DO_NOT_DISTURB
        | RoboVacEntityFeature.AUTO_RETURN
        | RoboVacEntityFeature.ROOM
        | RoboVacEntityFeature.ZONE
        | RoboVacEntityFeature.BOOST_IQ
        | RoboVacEntityFeature.MAP
        | RoboVacEntityFeature.CONSUMABLES
    )
    commands = {
        RobovacCommand.START_PAUSE: {
            "code": 2,
            "values": {"start": True, "pause": False},
        },
        RobovacCommand.DIRECTION: {
            "code": 3,
            "values": {
                "forward": "Forward",
                "left": "Left",
                "right": "Right",
            },
        },
        RobovacCommand.MODE: {
            "code": 5,
            "values": {
                "auto": "auto",
                "room": "Room",
                "spot": "Spot",
                "edge": "Edge",
                "nosweep": "Nosweep",
            },
        },
        RobovacCommand.STATUS: {
            "code": 15,
            "values": {
                "Charging": "Charging",
                "completed": "Completed",
                "Running": "Running",
                "Recharge": "Returning to Dock",
                "standby": "Standby",
                "Sleeping": "Sleeping",
            },
        },
        RobovacCommand.RETURN_HOME: {
            "code": 101,
            "values": {"return": True},
        },
        RobovacCommand.FAN_SPEED: {
            "code": 130,
            "values": {
                "quiet": "Quiet",
                "standard": "Standard",
                "turbo": "Turbo",
                "max": "Max",
            },
        },
        RobovacCommand.LOCATE: {
            "code": 103,
        },
        RobovacCommand.BATTERY: {
            "code": 104,
        },
        RobovacCommand.ERROR: {
            "code": 106,
        },
        RobovacCommand.DO_NOT_DISTURB: {
            "code": 107,
        },
        RobovacCommand.CLEANING_TIME: {
            "code": 109,
        },
        RobovacCommand.CLEANING_AREA: {
            "code": 110,
        },
        RobovacCommand.VOLUME: {
            "code": 111,
        },
        RobovacCommand.BOOST_IQ: {
            "code": 118,
        },
        RobovacCommand.AUTO_RETURN: {
            "code": 135,
        },
    }
