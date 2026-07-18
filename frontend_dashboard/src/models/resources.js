// Model layer: one declarative registry describing every GET resource the
// backend exposes (path, columns, filters). Adding a resource here is
// enough to get a nav entry, a filterable table, and pagination for free —
// mirrors the backend's registry-driven route wiring.

import { API_BASE_URL, apiDelete, apiGet, apiPatch, apiPost } from "./apiClient";

const TEXT = "text";
const DATE = "date";
const BOOL = "bool";

// Only zones and iot-sensors are backed by write endpoints on the backend
// (see backend_fastapi/app/api/routes/core.py + scada.py) — every other
// resource here has no `mutable` block and ResourcePage never renders
// create/edit/delete UI for it, mirroring the backend's ISP split between
// AbstractRepository (read-only) and MutableRepository.
export const RESOURCES = [
  {
    key: "zones",
    label: "Zones",
    section: "Core",
    path: "zones",
    columns: ["zone_id", "zone_name", "description"],
    filters: [],
    mutable: {
      idField: "zone_id",
      createFields: [
        { key: "zone_id", label: "Zone ID", type: TEXT, required: true },
        { key: "zone_name", label: "Zone name", type: TEXT, required: true },
        { key: "description", label: "Description", type: TEXT },
      ],
      editFields: [
        { key: "zone_name", label: "Zone name", type: TEXT, required: true },
        { key: "description", label: "Description", type: TEXT },
      ],
    },
  },
  {
    key: "permits",
    label: "Work Permits",
    section: "Core",
    path: "permits",
    columns: [
      "permit_id",
      "zone_id",
      "permit_type",
      "status",
      "issued_to",
      "valid_from",
      "valid_until",
      "hazard_multiplier",
      "baseline_risk",
    ],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "status", label: "Status", type: TEXT },
      { key: "permit_type", label: "Permit type", type: TEXT },
    ],
  },
  {
    key: "sensor-readings",
    label: "Sensor Readings (LEL Gas)",
    section: "Core",
    path: "sensor-readings",
    columns: ["sensor_id", "zone_id", "metric", "value", "status", "recorded_at"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "sensor_id", label: "Sensor ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "maintenance-records",
    label: "Maintenance Records",
    section: "Core",
    path: "maintenance-records",
    columns: ["maintenance_id", "zone_id", "sensor_id", "performed_by", "action", "outcome", "recorded_at"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "sensor_id", label: "Sensor ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "risk-events",
    label: "Compound Risk Events",
    section: "Core",
    path: "risk-events",
    columns: [
      "event_id",
      "zone_id",
      "permit_id",
      "a_score",
      "b_multiplier",
      "c_floor",
      "risk_score",
      "decision",
      "detected_at",
    ],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "decision", label: "Decision", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "rag-matches",
    label: "RAG Matches",
    section: "Core",
    path: "rag-matches",
    columns: ["match_id", "risk_event_id", "regulatory_ref", "rule_summary", "similarity_score"],
    filters: [{ key: "risk_event_id", label: "Risk event ID", type: TEXT }],
  },
  {
    key: "workers",
    label: "Workers",
    section: "Extended",
    path: "workers",
    columns: ["worker_id", "full_name", "role", "assigned_zone_id", "ppe_required"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "role", label: "Role", type: TEXT },
    ],
    mutable: {
      idField: "worker_id",
      createFields: [
        { key: "worker_id", label: "Worker ID", type: TEXT, required: true },
        { key: "full_name", label: "Full name", type: TEXT, required: true },
        { key: "role", label: "Role", type: TEXT, required: true },
        { key: "assigned_zone_id", label: "Assigned zone ID", type: TEXT },
        { key: "ppe_required", label: "PPE required", type: TEXT, required: true },
      ],
      editFields: [
        { key: "full_name", label: "Full name", type: TEXT, required: true },
        { key: "role", label: "Role", type: TEXT, required: true },
        { key: "assigned_zone_id", label: "Assigned zone ID", type: TEXT },
        { key: "ppe_required", label: "PPE required", type: TEXT, required: true },
      ],
    },
  },
  {
    key: "worker-locations",
    label: "Worker Locations",
    section: "Extended",
    path: "worker-locations",
    columns: ["worker_id", "zone_id", "pos_x", "pos_y", "recorded_at"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "worker_id", label: "Worker ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "cctv-events",
    label: "CCTV Events",
    section: "Extended",
    path: "cctv-events",
    columns: ["event_id", "camera_id", "zone_id", "event_type", "confidence", "recorded_at", "details"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "event_type", label: "Event type", type: TEXT },
      { key: "camera_id", label: "Camera ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "shift-logs",
    label: "Shift Logs",
    section: "Extended",
    path: "shift-logs",
    columns: [
      "shift_log_id",
      "zone_id",
      "operator_name",
      "shift_start",
      "shift_end",
      "equipment_status",
      "safety_observations",
      "handover_notes",
    ],
    filters: [{ key: "zone_id", label: "Zone", type: TEXT }],
  },
  {
    key: "near-miss-reports",
    label: "Near-Miss Reports",
    section: "Extended",
    path: "near-miss-reports",
    columns: ["report_id", "zone_id", "reported_by", "reported_at", "category", "description", "severity"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "category", label: "Category", type: TEXT },
      { key: "severity", label: "Severity", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "incident-reports",
    label: "Incident Reports",
    section: "Extended",
    path: "incident-reports",
    columns: ["incident_id", "zone_id", "occurred_at", "title", "description", "root_cause", "regulatory_ref", "severity"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "severity", label: "Severity", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "iot-sensors",
    label: "IoT Sensors",
    section: "SCADA",
    path: "iot-sensors",
    columns: ["sensor_id", "zone_id", "sensor_type", "unit", "install_location"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "sensor_type", label: "Sensor type", type: TEXT },
    ],
    mutable: {
      idField: "sensor_id",
      createFields: [
        { key: "sensor_id", label: "Sensor ID", type: TEXT, required: true },
        { key: "zone_id", label: "Zone ID", type: TEXT, required: true },
        { key: "sensor_type", label: "Sensor type", type: TEXT, required: true },
        { key: "unit", label: "Unit", type: TEXT, required: true },
        { key: "install_location", label: "Install location", type: TEXT },
      ],
      editFields: [
        { key: "zone_id", label: "Zone ID", type: TEXT, required: true },
        { key: "sensor_type", label: "Sensor type", type: TEXT, required: true },
        { key: "unit", label: "Unit", type: TEXT, required: true },
        { key: "install_location", label: "Install location", type: TEXT },
      ],
    },
  },
  {
    key: "scada-readings",
    label: "SCADA Readings",
    section: "SCADA",
    path: "scada-readings",
    columns: ["sensor_id", "zone_id", "value", "quality", "recorded_at"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "sensor_id", label: "Sensor ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "actuator-states",
    label: "Actuator States",
    section: "SCADA",
    path: "actuator-states",
    columns: ["actuator_id", "zone_id", "actuator_type", "state", "commanded_by", "changed_at"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "actuator_id", label: "Actuator ID", type: TEXT },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "plc-alarms",
    label: "PLC Alarms",
    section: "SCADA",
    path: "plc-alarms",
    columns: ["alarm_id", "zone_id", "sensor_id", "alarm_type", "severity", "message", "raised_at", "cleared_at", "acknowledged"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "severity", label: "Severity", type: TEXT },
      { key: "acknowledged", label: "Acknowledged", type: BOOL },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
  {
    key: "network-logs",
    label: "OT Network Logs",
    section: "SCADA",
    path: "network-logs",
    columns: ["packet_id", "protocol", "source_ip", "dest_ip", "function_code", "zone_id", "recorded_at", "payload_summary", "flagged_anomalous"],
    filters: [
      { key: "zone_id", label: "Zone", type: TEXT },
      { key: "protocol", label: "Protocol", type: TEXT },
      { key: "flagged_anomalous", label: "Flagged anomalous", type: BOOL },
      { key: "since", label: "Since", type: DATE },
      { key: "until", label: "Until", type: DATE },
    ],
  },
];

export function getResourceConfig(key) {
  return RESOURCES.find((resource) => resource.key === key) ?? null;
}

export function fetchResourceList(resourceConfig, params = {}) {
  return apiGet(API_BASE_URL, `/${resourceConfig.path}`, params);
}

// The three functions below only ever get called for resources with a
// `mutable` block — callers are expected to check resourceConfig.mutable
// first (ResourcePage does), same as the backend only wiring create/update/
// delete routes for zone and iot_sensor in the first place.
export function createResourceItem(resourceConfig, payload) {
  return apiPost(API_BASE_URL, `/${resourceConfig.path}`, payload);
}

export function updateResourceItem(resourceConfig, itemId, payload) {
  return apiPatch(API_BASE_URL, `/${resourceConfig.path}/${encodeURIComponent(itemId)}`, payload);
}

export function deleteResourceItem(resourceConfig, itemId) {
  return apiDelete(API_BASE_URL, `/${resourceConfig.path}/${encodeURIComponent(itemId)}`);
}
