"""iot-incident-agent: detect, explain and cost incidents in IoT device telemetry."""

from iot_incident_agent.detect import DetectorConfig, Incident, detect_incidents
from iot_incident_agent.synthetic import InjectedIncident, make_fleet

__all__ = ["DetectorConfig", "Incident", "InjectedIncident", "detect_incidents", "make_fleet"]
__version__ = "0.1.0"
