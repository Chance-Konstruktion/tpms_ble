"""Constants for the TPMS integration."""

DOMAIN = "tpms_ble"

# Config entry data / options keys
CONF_POSITION = "position"
CONF_VEHICLE = "vehicle"
CONF_SENSOR_NAME = "sensor_name"

# Possible wheel/tire positions to group sensors into a vehicle device
POSITIONS = [
    "front_left",
    "front_right",
    "rear_left",
    "rear_right",
    "spare",
    "front",
    "rear",
]

# Motorcycles typically only have 2 sensors
BIKE_POSITIONS = ["front", "rear"]

# Position -> suggested area (used by spatial dashboards like ha-spatialhub)
AREA_BY_POSITION = {
    "front_left": "Front Left",
    "front_right": "Front Right",
    "rear_left": "Rear Left",
    "rear_right": "Rear Right",
    "spare": "Spare",
    "front": "Front",
    "rear": "Rear",
}
