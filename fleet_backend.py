from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from config import (
    ALERT_COLORS,
    APP_SUBTITLE,
    APP_TITLE,
    DATA_DIR,
    DEFAULT_TIMEZONE,
    HISTORY_FILE,
    SNAPSHOT_FILE,
    STATUS_COLORS,
    STATUS_LABELS,
    STATUS_ORDER,
)


@dataclass(frozen=True)
class DashboardState:
    generated_at: str
    vehicles: List[Dict[str, object]]
    alerts: List[Dict[str, object]]
    metrics: Dict[str, int]
    map_center: Tuple[float, float]


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_snapshot(snapshot_file: Path = SNAPSHOT_FILE) -> Dict[str, object]:
    ensure_data_dir()
    if snapshot_file.exists():
        return json.loads(snapshot_file.read_text(encoding="utf-8"))
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "tick": 0,
        "vehicles": [],
        "alerts": [],
    }


def summarize_metrics(vehicles: List[Dict[str, object]], alerts: List[Dict[str, object]]) -> Dict[str, int]:
    status_counts = Counter(vehicle.get("status", "idle") for vehicle in vehicles)
    return {
        "total_vehicles": len(vehicles),
        "in_transit": status_counts.get("in_transit", 0),
        "idle": status_counts.get("idle", 0),
        "maintenance": status_counts.get("maintenance", 0),
        "active_alerts": len([item for item in alerts if item.get("severity") != "info"]),
        "critical_alerts": len([item for item in alerts if item.get("severity") == "critical"]),
    }


def _derive_map_center(vehicles: List[Dict[str, object]]) -> Tuple[float, float]:
    if not vehicles:
        return 28.6139, 77.2090
    average_lat = sum(float(vehicle["latitude"]) for vehicle in vehicles) / len(vehicles)
    average_lon = sum(float(vehicle["longitude"]) for vehicle in vehicles) / len(vehicles)
    return average_lat, average_lon


def _status_rank(status: str) -> int:
    try:
        return STATUS_ORDER.index(status)
    except ValueError:
        return len(STATUS_ORDER)


def build_dashboard_state(snapshot: Dict[str, object]) -> DashboardState:
    vehicles = list(snapshot.get("vehicles", []))
    alerts = list(snapshot.get("alerts", []))
    metrics = summarize_metrics(vehicles, alerts)
    generated_at = str(snapshot.get("generated_at", ""))
    return DashboardState(
        generated_at=generated_at,
        vehicles=vehicles,
        alerts=alerts,
        metrics=metrics,
        map_center=_derive_map_center(vehicles),
    )


def format_vehicle_rows(vehicles: List[Dict[str, object]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for vehicle in sorted(vehicles, key=lambda item: (_status_rank(str(item.get("status", "idle"))), str(item.get("name", "")))):
        rows.append(
            {
                "Vehicle": vehicle.get("name", "Unknown"),
                "Plate": vehicle.get("plate", "-"),
                "Status": STATUS_LABELS.get(str(vehicle.get("status", "idle")), str(vehicle.get("status", "idle")).title()),
                "Speed (km/h)": f"{float(vehicle.get('speed_kph', 0.0)):.1f}",
                "Fuel": f"{float(vehicle.get('fuel_pct', 0.0)):.1f}%",
                "Location": f"{float(vehicle.get('latitude', 0.0)):.4f}, {float(vehicle.get('longitude', 0.0)):.4f}",
                "Engine": f"{float(vehicle.get('engine_temp_c', 0.0)):.1f}°C",
                "Trip": str(vehicle.get("trip_id", "-")),
                "Sat": str(vehicle.get("satellite_count", "-")),
                "HDOP": f"{float(vehicle.get('hdop', 0.0)):.1f}",
            }
        )
    return rows


def format_alert_rows(alerts: List[Dict[str, object]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for alert in alerts[:8]:
        rows.append(
            {
                "severity": str(alert.get("severity", "info")),
                "message": str(alert.get("message", "")),
                "vehicle": str(alert.get("vehicle_name", "")),
                "timestamp": str(alert.get("timestamp", "")),
            }
        )
    return rows


def load_history_points(history_file: Path = HISTORY_FILE, limit: int = 12) -> List[Dict[str, object]]:
    ensure_data_dir()
    if not history_file.exists():
        return []
    lines = history_file.read_text(encoding="utf-8").splitlines()[-limit:]
    points: List[Dict[str, object]] = []
    for raw_line in lines:
        try:
            entry = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        tick = int(entry.get("tick", 0))
        vehicles = entry.get("vehicles", [])
        avg_speed = 0.0
        avg_fuel = 0.0
        if vehicles:
            avg_speed = sum(float(item.get("speed_kph", 0.0)) for item in vehicles) / len(vehicles)
            avg_fuel = sum(float(item.get("fuel_pct", 0.0)) for item in vehicles) / len(vehicles)
        points.append(
            {
                "tick": tick,
                "avg_speed": round(avg_speed, 1),
                "avg_fuel": round(avg_fuel, 1),
            }
        )
    return points
