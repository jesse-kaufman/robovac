"""RoboVac L35 Hybrid+ (T2182)"""
from homeassistant.components.vacuum import VacuumEntityFeature
from .base import RoboVacEntityFeature, RobovacCommand, RobovacModelDetails


class T2182(RobovacModelDetails):
    # Native entities for area, time, volume, DND, BoostIQ and fan speed
    expose_dps_entities = True

    # Values packed inside the base64 JSON datapoints (read by json_sensor.py)
    # (id, name, DPS, path, unit, optional value names)
    json_sensors = (
        ("voltage", "Battery voltage", "115", ("hardware", "voltage"), "V"),
        ("total_time", "Total cleaning time", "114", ("value", "type=AllTime", "value"), "s"),
        ("total_area", "Total cleaning area", "114", ("value", "type=AllArea", "value"), "m²"),
        ("clean_count", "Clean count", "114", ("value", "type=CleanCount", "value"), None),
        ("water_mode", "Water level", "112", ("value", "mode=waterMode", "level"), None),
        ("clean_level", "Clean level", "112", ("value", "mode=cleanLevel", "level"), None),
        ("clean_mode", "Clean mode", "112", ("value", "mode=cleanMode", "level"), None),
        ("box_type", "Box type", "112", ("value", "mode=BoxType", "level"), None),
        ("dock_type", "Dock type", "112", ("value", "mode=DockType", "level"), None),
        ("collect_mode", "Auto empty", "112", ("value", "mode=CollectMode", "level"), None,
         {"0": "Off", "1": "Every clean", "2": "Every other clean", "3": "Every 3rd clean"}),
        ("auto_uvc", "Auto UV", "112", ("value", "mode=autoUVC", "level"), None),
        ("multi_maps", "Multi maps", "117", ("MultiMaps",), None),
        ("uvc", "UV light", "113", ("value", "mode=UVC", "switch"), None),
        ("child_lock", "Child lock", "113", ("value", "mode=childSwitch", "switch"), None),
        ("ui_led", "UI LED", "113", ("value", "mode=UILED", "switch"), None),
        ("laser_avoidance", "Laser avoidance", "113", ("value", "mode=laserAvoidance", "switch"), None),
        ("collect", "Collect switch", "113", ("value", "mode=collectSwitch", "switch"), None),
        ("filter_used", "Filter usage", "116", ("consumable", "duration", "FM"), None),
        ("rolling_brush_used", "Rolling brush usage", "116", ("consumable", "duration", "RB"), None),
        ("side_brush_used", "Side brush usage", "116", ("consumable", "duration", "SB"), None),
        ("sensor_used", "Sensor usage", "116", ("consumable", "duration", "SS"), None),
    )

    homeassistant_features = (
        VacuumEntityFeature.CLEAN_SPOT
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
                "back": "Back",
                "left": "Left",
                "right": "Right",
            },
        },
        RobovacCommand.MODE: {
            "code": 5,
            "values": {
                "auto": "auto",
                "small_room": "SmallRoom",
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
    }
