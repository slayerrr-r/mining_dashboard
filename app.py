from __future__ import annotations

from datetime import datetime
from collections import Counter
from typing import Dict, List

import folium
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from streamlit_folium import st_folium

from config import ALERT_COLORS, APP_SUBTITLE, APP_TITLE, DEFAULT_TIMEZONE, SIMULATION_INTERVAL_SECONDS, STATUS_COLORS, STATUS_LABELS
from fleet_backend import build_dashboard_state, format_alert_rows, format_vehicle_rows, load_history_points, load_snapshot


st.set_page_config(page_title=APP_TITLE, page_icon="🚚", layout="wide", initial_sidebar_state="collapsed")


DASHBOARD_CSS = """
<style>
:root {
    --bg: #08111f;
    --panel: #112235;
    --panel-2: #16283d;
    --line: rgba(96, 165, 250, 0.18);
    --text: #e5eefb;
    --muted: #8fa3bc;
    --accent: #53b2ff;
}
html, body, [class*="css"] {
    background: radial-gradient(circle at top left, rgba(33, 104, 160, 0.22), transparent 32%), linear-gradient(180deg, #07111f 0%, #091622 100%);
    color: var(--text);
    font-family: "Segoe UI", "Trebuchet MS", sans-serif;
}
.block-container {
    padding-top: 1rem;
    padding-bottom: 1rem;
}
.hero {
    border: 1px solid var(--line);
    border-radius: 20px;
    padding: 1rem 1.25rem;
    background: linear-gradient(135deg, rgba(16, 34, 53, 0.95), rgba(12, 23, 38, 0.95));
    box-shadow: 0 18px 50px rgba(0, 0, 0, 0.28);
}
.hero-title {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 1.4rem;
    font-weight: 700;
    color: #dfefff;
    letter-spacing: 0.02em;
}
.hero-subtitle {
    color: var(--muted);
    margin-top: 0.2rem;
    font-size: 0.95rem;
}
.live-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.35rem 0.7rem;
    border-radius: 999px;
    background: rgba(34, 197, 94, 0.12);
    color: #7cf2a2;
    font-size: 0.85rem;
    font-weight: 700;
    border: 1px solid rgba(34, 197, 94, 0.22);
}
.metric-card, .panel {
    border: 1px solid var(--line);
    border-radius: 18px;
    background: linear-gradient(180deg, rgba(17, 34, 53, 0.98), rgba(14, 27, 42, 0.98));
    box-shadow: 0 14px 40px rgba(0, 0, 0, 0.24);
}
.metric-card {
    padding: 1rem 1rem 0.85rem 1rem;
    min-height: 96px;
}
.metric-label {
    color: var(--muted);
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
}
.metric-value {
    margin-top: 0.4rem;
    font-size: 1.8rem;
    font-weight: 800;
    color: #f7fbff;
}
.metric-note {
    margin-top: 0.2rem;
    color: var(--muted);
    font-size: 0.78rem;
}
.stat-surface {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
}
.mini-card {
    border: 1px solid rgba(96, 165, 250, 0.16);
    border-radius: 16px;
    background: linear-gradient(180deg, rgba(12, 26, 41, 0.95), rgba(10, 20, 33, 0.95));
    padding: 0.85rem 0.95rem;
}
.mini-label {
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.12em;
    font-size: 0.68rem;
}
.mini-value {
    margin-top: 0.3rem;
    color: #f6fbff;
    font-size: 1.25rem;
    font-weight: 800;
}
.status-row {
    display: grid;
    grid-template-columns: 98px 1fr 34px;
    gap: 0.65rem;
    align-items: center;
    margin: 0.55rem 0;
}
.status-bar {
    height: 10px;
    border-radius: 999px;
    overflow: hidden;
    background: rgba(148, 163, 184, 0.12);
}
.status-fill {
    height: 100%;
    border-radius: 999px;
}
.panel {
    padding: 1rem;
}
.panel-title {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.75rem;
    color: #eef6ff;
    font-weight: 700;
    letter-spacing: 0.01em;
}
.badge-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    border-radius: 999px;
    padding: 0.2rem 0.55rem;
    font-size: 0.75rem;
    font-weight: 700;
    border: 1px solid rgba(148, 163, 184, 0.2);
}
.alert-row {
    display: grid;
    grid-template-columns: 12px 1fr auto;
    gap: 0.75rem;
    align-items: start;
    padding: 0.65rem 0.15rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.1);
}
.alert-row:last-child {
    border-bottom: none;
}
.alert-dot {
    width: 12px;
    height: 12px;
    border-radius: 999px;
    margin-top: 0.25rem;
}
.alert-message {
    color: #edf5ff;
    font-size: 0.92rem;
}
.alert-meta {
    color: var(--muted);
    font-size: 0.74rem;
    white-space: nowrap;
}
.table-wrap table {
    width: 100%;
    border-collapse: collapse;
}
.table-wrap thead th {
    color: #9eb4ce;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    text-align: left;
    padding: 0.8rem 0.55rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}
.table-wrap tbody td {
    color: #edf4ff;
    padding: 0.8rem 0.55rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.08);
    font-size: 0.9rem;
}
.status-tag {
    display: inline-flex;
    align-items: center;
    border-radius: 999px;
    padding: 0.2rem 0.55rem;
    font-size: 0.76rem;
    font-weight: 700;
}
.footer-note {
    color: var(--muted);
    font-size: 0.85rem;
    margin-top: 0.4rem;
}
</style>
"""


st.markdown(DASHBOARD_CSS, unsafe_allow_html=True)
st_autorefresh(interval=int(SIMULATION_INTERVAL_SECONDS * 1000), key="fleet-dashboard-refresh")

snapshot = load_snapshot()
dashboard_state = build_dashboard_state(snapshot)
vehicle_rows = format_vehicle_rows(dashboard_state.vehicles)
alert_rows = format_alert_rows(dashboard_state.alerts)
history_points = load_history_points()

st.markdown(
    f"""
    <div class="hero">
        <div style="display:flex;justify-content:space-between;gap:1rem;align-items:flex-start;flex-wrap:wrap;">
            <div>
                <div class="hero-title">🚚 {APP_TITLE}</div>
                <div class="hero-subtitle">{APP_SUBTITLE}</div>
            </div>
            <div style="display:flex;flex-direction:column;align-items:flex-end;gap:0.45rem;">
                <div class="live-badge">● LIVE</div>
                <div class="footer-note">Updated {dashboard_state.generated_at[:19].replace('T', ' ') if dashboard_state.generated_at else datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")

metric_columns = st.columns(6)
metrics = [
    ("Total Vehicles", dashboard_state.metrics["total_vehicles"], "Fleet on road"),
    ("In Transit", dashboard_state.metrics["in_transit"], "Moving now"),
    ("Idle", dashboard_state.metrics["idle"], "Waiting / parked"),
    ("Maintenance", dashboard_state.metrics["maintenance"], "Service state"),
    ("Active Alerts", dashboard_state.metrics["active_alerts"], "Needs attention"),
    ("Critical Alerts", dashboard_state.metrics["critical_alerts"], "Immediate action"),
]

for column, (label, value, note) in zip(metric_columns, metrics):
    with column:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-note">{note}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.write("")

moving_ratio = 0.0
avg_speed = 0.0
avg_fuel = 0.0
avg_temp = 0.0
status_counter = Counter(str(vehicle.get("status", "idle")) for vehicle in dashboard_state.vehicles)
if dashboard_state.vehicles:
    avg_speed = sum(float(vehicle.get("speed_kph", 0.0)) for vehicle in dashboard_state.vehicles) / len(dashboard_state.vehicles)
    avg_fuel = sum(float(vehicle.get("fuel_pct", 0.0)) for vehicle in dashboard_state.vehicles) / len(dashboard_state.vehicles)
    avg_temp = sum(float(vehicle.get("engine_temp_c", 0.0)) for vehicle in dashboard_state.vehicles) / len(dashboard_state.vehicles)
    moving_ratio = sum(1 for vehicle in dashboard_state.vehicles if float(vehicle.get("speed_kph", 0.0)) > 5.0) / len(dashboard_state.vehicles)

st.markdown('<div class="stat-surface">', unsafe_allow_html=True)
for label, value, note in [
    ("Average Speed", f"{avg_speed:.1f} km/h", "Fleet velocity"),
    ("Average Fuel", f"{avg_fuel:.1f}%", "Remaining fuel"),
    ("Average Engine Temp", f"{avg_temp:.1f}°C", "Thermal state"),
    ("Moving Ratio", f"{moving_ratio * 100:.0f}%", "Vehicles active"),
]:
    st.markdown(
        f"""
        <div class="mini-card">
            <div class="mini-label">{label}</div>
            <div class="mini-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
st.markdown('</div>', unsafe_allow_html=True)

st.write("")

left_panel, right_panel = st.columns([1.9, 1])

with left_panel:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Fleet Map <span class="badge-pill">Live positions</span></div>', unsafe_allow_html=True)
    if dashboard_state.vehicles:
        center_lat, center_lon = dashboard_state.map_center
        map_figure = folium.Map(location=[center_lat, center_lon], zoom_start=11, tiles="CartoDB dark_matter", control_scale=True)
        for vehicle in dashboard_state.vehicles:
            status = str(vehicle.get("status", "idle"))
            color = STATUS_COLORS.get(status, "#9CA3AF")
            trail = vehicle.get("trail", [])
            popup_html = f"<b>{vehicle.get('name', 'Unknown')}</b><br>{vehicle.get('plate', '-')}<br>Status: {STATUS_LABELS.get(status, status.title())}<br>Speed: {float(vehicle.get('speed_kph', 0.0)):.1f} km/h"
            if isinstance(trail, list) and len(trail) > 1:
                folium.PolyLine(locations=trail, color=color, weight=3, opacity=0.55, dash_array="8, 8").add_to(map_figure)
            folium.CircleMarker(
                location=[float(vehicle.get("latitude", 0.0)), float(vehicle.get("longitude", 0.0))],
                radius=8,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.95,
                popup=folium.Popup(popup_html, max_width=250),
                tooltip=str(vehicle.get("name", "Vehicle")),
            ).add_to(map_figure)
        st_folium(map_figure, height=420, width=None, returned_objects=[])
    else:
        st.info("Start the simulator to see vehicles appear on the map.")
    st.markdown('</div>', unsafe_allow_html=True)

with right_panel:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown(
        f'<div class="panel-title">Recent Alerts <span class="badge-pill">{len(alert_rows)}</span></div>',
        unsafe_allow_html=True,
    )
    if alert_rows:
        for alert in alert_rows:
            severity = alert["severity"]
            dot_color = ALERT_COLORS.get(severity, ALERT_COLORS["info"])
            timestamp_text = alert["timestamp"].replace("T", " ").replace("Z", "")[:19]
            st.markdown(
                f"""
                <div class="alert-row">
                    <div class="alert-dot" style="background:{dot_color};box-shadow:0 0 10px {dot_color};"></div>
                    <div class="alert-message">{alert['message']}<div class="footer-note">{alert['vehicle']}</div></div>
                    <div class="alert-meta">{timestamp_text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.success("No active alerts right now.")
    st.markdown('<div class="panel-title" style="margin-top:0.85rem;">Fleet Status <span class="badge-pill">Distribution</span></div>', unsafe_allow_html=True)
    for status_key, label in [("in_transit", "Moving"), ("idle", "Idle"), ("maintenance", "Maintenance"), ("out_of_service", "Out")]:
        count = status_counter.get(status_key, 0)
        percent = (count / len(dashboard_state.vehicles) * 100.0) if dashboard_state.vehicles else 0.0
        color = STATUS_COLORS.get(status_key, "#9CA3AF")
        st.markdown(
            f"""
            <div class="status-row">
                <div class="mini-label" style="margin:0;">{label}</div>
                <div class="status-bar"><div class="status-fill" style="width:{percent:.1f}%;background:{color};"></div></div>
                <div class="mini-label" style="text-align:right;">{count}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

st.write("")

bottom_left, bottom_right = st.columns([1.45, 1])

with bottom_left:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown(f'<div class="panel-title">Fleet Vehicles <span class="badge-pill">{len(vehicle_rows)} vehicles</span></div>', unsafe_allow_html=True)
    if vehicle_rows:
        table_html = ["<div class='table-wrap'><table><thead><tr>"]
        for heading in vehicle_rows[0].keys():
            table_html.append(f"<th>{heading}</th>")
        table_html.append("</tr></thead><tbody>")
        for row in vehicle_rows:
            table_html.append("<tr>")
            for key, value in row.items():
                if key == "Status":
                    status_key = str(value).lower().replace(" ", "_")
                    color = STATUS_COLORS.get(status_key, "#9CA3AF")
                    value = f"<span class='status-tag' style='background:{color}22;color:{color};border:1px solid {color}33;'>{value}</span>"
                table_html.append(f"<td>{value}</td>")
            table_html.append("</tr>")
        table_html.append("</tbody></table></div>")
        st.markdown("".join(table_html), unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

with bottom_right:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">Telemetry Trend <span class="badge-pill">Rolling history</span></div>', unsafe_allow_html=True)
    if history_points:
        chart_frame = pd.DataFrame(history_points)
        st.line_chart(chart_frame.set_index("tick")[['avg_speed', 'avg_fuel']])
    else:
        st.info("Let the simulator write a few ticks to show the trend chart.")
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown(
    f"<div class='footer-note'>Timezone: {DEFAULT_TIMEZONE} | Generated at: {dashboard_state.generated_at or 'waiting for data'}</div>",
    unsafe_allow_html=True,
)
