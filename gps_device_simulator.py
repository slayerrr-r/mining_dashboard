from __future__ import annotations

import argparse
import json
import math
import random
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

from config import (
    DATA_DIR,
    HISTORY_FILE,
    ROUTES,
    SIMULATION_INTERVAL_SECONDS,
    SNAPSHOT_FILE,
    STATUS_LABELS,
    VEHICLE_PROFILES,
    LOW_FUEL_THRESHOLD,
    CRITICAL_FUEL_THRESHOLD,
    OVERHEAT_THRESHOLD_C,
    CRITICAL_OVERHEAT_THRESHOLD_C,
    SPEED_BUFFER_KPH,
)


@dataclass
class VehicleState:
    vehicle_id: str
    status: str
    speed_kph: float
    fuel_pct: float
    engine_temp_c: float
    battery_v: float
    odometer_km: float
    rpm: int
    latitude: float
    longitude: float
    heading_deg: float
    route_index: int
    route_progress: float
    trip_id: str
    ignition: bool
    satellite_count: int
    hdop: float
    last_update: str
    alerts: List[Dict[str, str]] = field(default_factory=list)
    trail: List[Tuple[float, float]] = field(default_factory=list)


class FleetSimulator:
    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.state: Dict[str, VehicleState] = {}
        self.tick = 0
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._bootstrap()

    def _bootstrap(self) -> None:
        for index, profile in enumerate(VEHICLE_PROFILES, start=1):
            route = ROUTES[profile.route_key]
            latitude, longitude = route[0]
            status = self.rng.choices(
                population=["in_transit", "idle", "maintenance"],
                weights=[0.45, 0.45, 0.10],
                k=1,
            )[0]
            base_speed = 0.0 if status != "in_transit" else self.rng.uniform(18.0, 48.0)
            base_fuel = self.rng.uniform(28.0, 92.0)
            battery_v = round(self.rng.uniform(12.1, 13.0), 1)
            temp = self.rng.uniform(74.0, 92.0)
            trip_id = self._build_trip_id(profile.vehicle_id, index)
            self.state[profile.vehicle_id] = VehicleState(
                vehicle_id=profile.vehicle_id,
                status=status,
                speed_kph=round(base_speed, 1),
                fuel_pct=round(base_fuel, 1),
                engine_temp_c=round(temp, 1),
                battery_v=battery_v,
                odometer_km=round(self.rng.uniform(14200, 86400), 1),
                rpm=int(self.rng.uniform(700, 2200) if status == "idle" else self.rng.uniform(1200, 3200)),
                latitude=latitude,
                longitude=longitude,
                heading_deg=round(self.rng.uniform(0, 359), 1),
                route_index=0,
                route_progress=0.0,
                trip_id=trip_id,
                ignition=status != "out_of_service",
                satellite_count=self.rng.randint(10, 15),
                hdop=round(self.rng.uniform(0.7, 1.7), 1),
                last_update=datetime.now(timezone.utc).isoformat(),
                trail=[(latitude, longitude)],
            )

    def _build_trip_id(self, vehicle_id: str, index: int) -> str:
        return f"TRIP-{vehicle_id.split('-')[-1]}-{index:03d}"

    def _next_status(self, current_status: str) -> str:
        roll = self.rng.random()
        if current_status == "maintenance":
            return "idle" if roll > 0.30 else "maintenance"
        if current_status == "out_of_service":
            return "maintenance" if roll > 0.55 else "out_of_service"
        if current_status == "idle":
            if roll < 0.30:
                return "in_transit"
            if roll < 0.40:
                return "maintenance"
            return "idle"
        if roll < 0.20:
            return "idle"
        if roll < 0.30:
            return "maintenance"
        return "in_transit"

    def _advance_route(
        self,
        latitude: float,
        longitude: float,
        route: List[Tuple[float, float]],
        route_index: int,
        speed_kph: float,
    ) -> Tuple[float, float, int, float, float]:
        target_lat, target_lon = route[(route_index + 1) % len(route)]
        distance_step_km = max(speed_kph, 6.0) / 3600.0 * SIMULATION_INTERVAL_SECONDS
        heading = math.degrees(math.atan2(target_lon - longitude, target_lat - latitude))
        if heading < 0:
            heading += 360.0
        delta_lat = target_lat - latitude
        delta_lon = target_lon - longitude
        avg_lat = (latitude + target_lat) / 2.0
        segment_distance_km = math.hypot(delta_lat * 111.0, delta_lon * 111.0 * math.cos(math.radians(avg_lat)))
        if segment_distance_km < 0.02:
            route_index = (route_index + 1) % len(route)
            return target_lat, target_lon, route_index, heading, distance_step_km
        progress = min(1.0, distance_step_km / max(segment_distance_km, 0.05))
        new_lat = latitude + delta_lat * progress
        new_lon = longitude + delta_lon * progress
        if progress >= 0.95:
            route_index = (route_index + 1) % len(route)
        return new_lat, new_lon, route_index, heading, distance_step_km

    def _vehicle_alerts(
        self,
        profile_name: str,
        state: VehicleState,
        profile_max_speed: float,
    ) -> List[Dict[str, str]]:
        alerts: List[Dict[str, str]] = []
        if state.speed_kph > profile_max_speed + SPEED_BUFFER_KPH:
            alerts.append(
                self._alert(profile_name, state.vehicle_id, "critical", f"Critical speeding at {state.speed_kph:.0f} km/h (limit {profile_max_speed:.0f})")
            )
        elif state.speed_kph > profile_max_speed:
            alerts.append(
                self._alert(profile_name, state.vehicle_id, "warning", f"Speed warning at {state.speed_kph:.0f} km/h")
            )

        if state.fuel_pct <= CRITICAL_FUEL_THRESHOLD:
            alerts.append(self._alert(profile_name, state.vehicle_id, "critical", f"Critical fuel at {state.fuel_pct:.1f}%"))
        elif state.fuel_pct <= LOW_FUEL_THRESHOLD:
            alerts.append(self._alert(profile_name, state.vehicle_id, "warning", f"Low fuel at {state.fuel_pct:.1f}%"))

        if state.engine_temp_c >= CRITICAL_OVERHEAT_THRESHOLD_C:
            alerts.append(self._alert(profile_name, state.vehicle_id, "critical", f"Engine overheating at {state.engine_temp_c:.1f}°C"))
        elif state.engine_temp_c >= OVERHEAT_THRESHOLD_C:
            alerts.append(self._alert(profile_name, state.vehicle_id, "warning", f"Engine temperature high at {state.engine_temp_c:.1f}°C"))

        if state.status == "maintenance":
            alerts.append(self._alert(profile_name, state.vehicle_id, "info", "Vehicle flagged for maintenance check"))
        return alerts

    def _alert(self, vehicle_name: str, vehicle_id: str, severity: str, message: str) -> Dict[str, str]:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "vehicle_id": vehicle_id,
            "vehicle_name": vehicle_name,
            "severity": severity,
            "message": message,
        }

    def _status_for_tick(self, index: int, current_status: str) -> str:
        phase = (self.tick + index) % 6
        if phase in {0, 1}:
            return "in_transit"
        if phase in {2, 3}:
            return "idle"
        if current_status == "maintenance" and self.rng.random() < 0.35:
            return "maintenance"
        return "maintenance" if index % 5 == 0 else "in_transit"

    def step(self) -> Dict[str, object]:
        self.tick += 1
        snapshot_alerts: List[Dict[str, str]] = []
        vehicles_payload: List[Dict[str, object]] = []

        for index, profile in enumerate(VEHICLE_PROFILES, start=1):
            state = self.state[profile.vehicle_id]
            route = ROUTES[profile.route_key]
            previous_status = state.status
            state.status = self._status_for_tick(index, self._next_status(state.status))
            if state.status == "in_transit":
                target_speed = self.rng.uniform(22.0, min(profile.max_speed_kph - 5.0, 96.0))
                speed_delta = target_speed - state.speed_kph
                state.speed_kph += max(min(speed_delta, 9.0), -11.5)
                state.latitude, state.longitude, state.route_index, state.heading_deg, distance_step_km = self._advance_route(
                    state.latitude,
                    state.longitude,
                    route,
                    state.route_index,
                    state.speed_kph,
                )
                state.odometer_km += distance_step_km
                state.engine_temp_c = min(122.0, state.engine_temp_c + self.rng.uniform(0.15, 1.0))
                state.fuel_pct = max(0.0, state.fuel_pct - (0.04 + state.speed_kph / 1200.0))
                state.rpm = int(self.rng.uniform(1400, 2600) + state.speed_kph * 15)
                state.ignition = True
            elif state.status == "idle":
                state.speed_kph = max(0.0, state.speed_kph - self.rng.uniform(6.5, 14.5))
                state.engine_temp_c = max(68.0, state.engine_temp_c - self.rng.uniform(0.2, 0.8))
                state.fuel_pct = max(0.0, state.fuel_pct - 0.01)
                state.rpm = int(self.rng.uniform(700, 950))
                state.latitude += self.rng.uniform(-0.00005, 0.00005)
                state.longitude += self.rng.uniform(-0.00005, 0.00005)
                state.ignition = True
            elif state.status == "maintenance":
                state.speed_kph = 0.0
                state.engine_temp_c = max(62.0, state.engine_temp_c - self.rng.uniform(0.6, 1.4))
                state.fuel_pct = max(0.0, state.fuel_pct - 0.005)
                state.rpm = 0
                state.ignition = False
            else:
                state.speed_kph = 0.0
                state.engine_temp_c = max(58.0, state.engine_temp_c - self.rng.uniform(0.6, 1.0))
                state.rpm = 0
                state.ignition = False

            state.battery_v = round(max(11.6, min(13.2, state.battery_v + self.rng.uniform(-0.04, 0.04))), 1)
            state.satellite_count = max(7, min(18, state.satellite_count + self.rng.randint(-1, 1)))
            state.hdop = round(max(0.6, min(2.4, state.hdop + self.rng.uniform(-0.1, 0.1))), 1)
            state.last_update = datetime.now(timezone.utc).isoformat()
            state.trail.append((round(state.latitude, 6), round(state.longitude, 6)))
            state.trail = state.trail[-8:]

            alerts = self._vehicle_alerts(profile.name, state, profile.max_speed_kph)
            state.alerts = alerts
            snapshot_alerts.extend(alerts)

            if state.status != previous_status:
                snapshot_alerts.append(
                    self._alert(
                        profile.name,
                        profile.vehicle_id,
                        "info",
                        f"Status changed from {STATUS_LABELS.get(previous_status, previous_status.title())} to {STATUS_LABELS.get(state.status, state.status.title())}",
                    )
                )

            if self.rng.random() < 0.06 and state.status == "in_transit":
                snapshot_alerts.append(self._alert(profile.name, profile.vehicle_id, "warning", "Harsh brake detected"))
            if self.rng.random() < 0.03 and state.status in {"in_transit", "idle"}:
                snapshot_alerts.append(self._alert(profile.name, profile.vehicle_id, "info", "GPS jitter detected"))
            if self.tick % 2 == 0 and index % 4 == 0:
                snapshot_alerts.append(self._alert(profile.name, profile.vehicle_id, "info", "Live telemetry heartbeat received"))

            vehicles_payload.append(
                {
                    "vehicle_id": profile.vehicle_id,
                    "name": profile.name,
                    "plate": profile.plate,
                    "type": profile.vehicle_type,
                    "color": profile.color,
                    "status": state.status,
                    "status_label": STATUS_LABELS[state.status],
                    "speed_kph": round(state.speed_kph, 1),
                    "fuel_pct": round(state.fuel_pct, 1),
                    "engine_temp_c": round(state.engine_temp_c, 1),
                    "battery_v": state.battery_v,
                    "odometer_km": round(state.odometer_km, 1),
                    "rpm": state.rpm,
                    "latitude": round(state.latitude, 6),
                    "longitude": round(state.longitude, 6),
                    "heading_deg": round(state.heading_deg, 1),
                    "trip_id": state.trip_id,
                    "ignition": state.ignition,
                    "satellite_count": state.satellite_count,
                    "hdop": state.hdop,
                    "trail": [[lat, lon] for lat, lon in state.trail],
                    "alerts": alerts,
                }
            )

        active_alerts = sorted(snapshot_alerts, key=lambda item: (item["severity"], item["timestamp"]), reverse=True)
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "tick": self.tick,
            "vehicles": vehicles_payload,
            "alerts": active_alerts,
        }
        return payload

    def run(self, interval_seconds: float = SIMULATION_INTERVAL_SECONDS) -> None:
        while True:
            snapshot = self.step()
            SNAPSHOT_FILE.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
            with HISTORY_FILE.open("a", encoding="utf-8") as history_file:
                history_file.write(json.dumps(snapshot) + "\n")
            print(f"[{snapshot['generated_at']}] wrote {len(snapshot['vehicles'])} vehicle records and {len(snapshot['alerts'])} alerts")
            time.sleep(interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate live GPS telemetry for the fleet dashboard")
    parser.add_argument("--interval", type=float, default=SIMULATION_INTERVAL_SECONDS, help="Seconds between telemetry updates")
    args = parser.parse_args()
    simulator = FleetSimulator()
    simulator.run(interval_seconds=args.interval)


if __name__ == "__main__":
    main()
