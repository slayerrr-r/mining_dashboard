from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class VehicleProfile:
    vehicle_id: str
    name: str
    plate: str
    vehicle_type: str
    color: str
    fuel_capacity_l: float
    max_speed_kph: float
    base_location: Tuple[float, float]
    route_key: str


APP_TITLE = "Fleet Manager - Telematics Dashboard"
APP_SUBTITLE = "Live fleet telemetry, alerts, and vehicle tracking"

DATA_DIR = Path("data")
SNAPSHOT_FILE = DATA_DIR / "live_snapshot.json"
HISTORY_FILE = DATA_DIR / "telemetry_history.jsonl"

SIMULATION_INTERVAL_SECONDS = 10.0
DEFAULT_TIMEZONE = "Asia/Kolkata"

VEHICLE_PROFILES: List[VehicleProfile] = [
    VehicleProfile("veh-001", "2024 Toyota Camry", "DL-01-AB-1234", "Sedan", "#2F7CF6", 55.0, 132.0, (28.6308, 77.2172), "north_loop"),
    VehicleProfile("veh-002", "2023 Honda City", "DL-02-CD-5678", "Sedan", "#18B4E9", 50.0, 128.0, (28.6357, 77.2245), "inner_ring"),
    VehicleProfile("veh-003", "2025 Tata Nexon EV", "DL-03-EF-9012", "SUV", "#25C06D", 100.0, 118.0, (28.5922, 77.1715), "south_west"),
    VehicleProfile("veh-004", "2024 Mahindra XUV700", "MH-01-GH-3456", "SUV", "#FF9F1C", 60.0, 145.0, (28.5608, 77.2183), "east_corridor"),
    VehicleProfile("veh-005", "2024 Maruti Suzuki Swift", "KA-01-IJ-7890", "Hatchback", "#F94144", 42.0, 125.0, (28.5707, 77.1764), "outer_ring"),
    VehicleProfile("veh-006", "2024 Hyundai Creta", "HR-02-KL-2468", "SUV", "#06D6A0", 50.0, 135.0, (28.6168, 77.2085), "north_loop"),
    VehicleProfile("veh-007", "2024 Kia Seltos", "RJ-03-MN-3579", "SUV", "#FFD166", 50.0, 138.0, (28.6032, 77.2021), "inner_ring"),
    VehicleProfile("veh-008", "2024 Tata Altroz", "UP-04-OP-4680", "Hatchback", "#EF476F", 37.0, 122.0, (28.6013, 77.1905), "south_west"),
    VehicleProfile("veh-009", "2024 Toyota Fortuner", "PB-05-QR-5791", "SUV", "#118AB2", 80.0, 150.0, (28.5894, 77.2219), "east_corridor"),
    VehicleProfile("veh-010", "2024 Honda Amaze", "DL-06-ST-6802", "Sedan", "#8338EC", 35.0, 120.0, (28.5816, 77.1876), "outer_ring"),
    VehicleProfile("veh-011", "2024 Maruti Ertiga", "DL-07-UV-7913", "MPV", "#FF9F1C", 45.0, 126.0, (28.6241, 77.2357), "north_loop"),
    VehicleProfile("veh-012", "2024 Mahindra Scorpio", "MH-08-WX-8024", "SUV", "#25C06D", 65.0, 142.0, (28.5745, 77.2112), "inner_ring"),
    VehicleProfile("veh-013", "2024 Tata Tigor", "UP-09-YZ-9135", "Sedan", "#38BDF8", 40.0, 118.0, (28.5662, 77.1994), "south_west"),
    VehicleProfile("veh-014", "2024 Hyundai Venue", "HR-10-AB-0246", "SUV", "#F97316", 45.0, 130.0, (28.6078, 77.2284), "east_corridor"),
    VehicleProfile("veh-015", "2024 Kia Sonet", "RJ-11-CD-1357", "SUV", "#22C55E", 45.0, 131.0, (28.5951, 77.1751), "outer_ring"),
    VehicleProfile("veh-016", "2024 Ford Endeavour", "DL-12-EF-2468", "SUV", "#3B82F6", 80.0, 145.0, (28.6105, 77.2146), "north_loop"),
    VehicleProfile("veh-017", "2024 Skoda Slavia", "UP-13-GH-3579", "Sedan", "#A855F7", 50.0, 136.0, (28.6208, 77.2231), "inner_ring"),
    VehicleProfile("veh-018", "2024 Nissan Magnite", "KA-14-IJ-4680", "SUV", "#10B981", 40.0, 124.0, (28.5883, 77.1838), "south_west"),
    VehicleProfile("veh-019", "2024 Renault Kiger", "PB-15-KL-5791", "SUV", "#E11D48", 40.0, 123.0, (28.5986, 77.2049), "east_corridor"),
    VehicleProfile("veh-020", "2024 MG Hector", "DL-16-MN-6802", "SUV", "#14B8A6", 60.0, 137.0, (28.5795, 77.1947), "outer_ring"),
]

ROUTES: Dict[str, List[Tuple[float, float]]] = {
    "north_loop": [
        (28.6408, 77.2125),
        (28.6502, 77.2201),
        (28.6462, 77.2384),
        (28.6325, 77.2436),
        (28.6231, 77.2310),
        (28.6268, 77.2150),
    ],
    "inner_ring": [
        (28.6321, 77.2142),
        (28.6412, 77.2315),
        (28.6340, 77.2465),
        (28.6189, 77.2441),
        (28.6122, 77.2264),
        (28.6210, 77.2108),
    ],
    "south_west": [
        (28.5968, 77.1592),
        (28.6084, 77.1681),
        (28.6111, 77.1835),
        (28.6025, 77.1943),
        (28.5890, 77.1874),
        (28.5851, 77.1708),
    ],
    "east_corridor": [
        (28.5605, 77.2041),
        (28.5706, 77.2174),
        (28.5798, 77.2385),
        (28.5693, 77.2521),
        (28.5534, 77.2460),
        (28.5487, 77.2237),
    ],
    "outer_ring": [
        (28.5798, 77.1655),
        (28.5928, 77.1732),
        (28.5960, 77.1925),
        (28.5865, 77.2061),
        (28.5720, 77.1978),
        (28.5676, 77.1802),
    ],
}

STATUS_ORDER = ["in_transit", "idle", "maintenance", "out_of_service"]
STATUS_LABELS = {
    "in_transit": "In Transit",
    "idle": "Idle",
    "maintenance": "Maintenance",
    "out_of_service": "Out of Service",
}

STATUS_COLORS = {
    "in_transit": "#25C06D",
    "idle": "#9CA3AF",
    "maintenance": "#FF9F1C",
    "out_of_service": "#EF4444",
}

ALERT_COLORS = {
    "info": "#38BDF8",
    "warning": "#FBBF24",
    "critical": "#EF4444",
}

LOW_FUEL_THRESHOLD = 18.0
CRITICAL_FUEL_THRESHOLD = 8.0
OVERHEAT_THRESHOLD_C = 108.0
CRITICAL_OVERHEAT_THRESHOLD_C = 118.0
SPEED_BUFFER_KPH = 10.0
