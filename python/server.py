import sys
from pathlib import Path
from typing import Literal

# Garante que o Python encontre bridge.py mesmo rodando `mcp dev python/server.py` da raiz
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp.server.mcpserver import MCPServer
from bridge import SensorSimulatorBridge

mcp = MCPServer("Virtual Sensor Simulation Bridge")
bridge = SensorSimulatorBridge()


@mcp.resource("sensors://catalog")
def get_sensor_catalog() -> str:
    """Technical specification and nominal operating ranges for all simulated physical sensors."""
    return (
        "Virtual Sensor Catalog:\n"
        "- temp_01 (Temperature Sensor): unit=C, nominal_range=[20.0, 35.0], default_noise=0.2\n"
        "- lidar_01 (1D LiDAR Distance Sensor): unit=m, nominal_range=[0.2, 20.0], default_noise=0.05\n"
        "- imu_01 (Accelerometer / IMU Z-Axis): unit=m/s2, nominal_range=[9.5, 10.1], default_noise=0.02\n"
    )


@mcp.tool()
async def read_sensor(sensor_id: Literal["temp_01", "lidar_01", "imu_01"]) -> dict:
    """Read real-time telemetry from a simulated C++ physical sensor."""
    return await bridge.send_command({"cmd": "READ", "sensor_id": sensor_id})


@mcp.tool()
async def configure_sensor(
    sensor_id: Literal["temp_01", "lidar_01", "imu_01"],
    noise_stddev: float = 0.1,
    fault_mode: Literal["HEALTHY", "NOISY", "FROZEN"] = "HEALTHY",
) -> dict:
    """Update noise level or inject fault modes into a virtual sensor in real time."""
    if not (0.0 <= noise_stddev <= 5.0):
        return {"ok": False, "error": "noise_stddev must be between 0.0 and 5.0"}
    return await bridge.send_command(
        {
            "cmd": "CONFIG",
            "sensor_id": sensor_id,
            "noise": noise_stddev,
            "fault_mode": fault_mode,
        }
    )


@mcp.tool()
async def advance_simulation(steps: int = 1) -> dict:
    """Advance the C++ physics simulation clock by N discrete ticks."""
    if not (1 <= steps <= 1000):
        return {"ok": False, "error": "steps must be between 1 and 1000"}
    return await bridge.send_command({"cmd": "STEP", "steps": steps})


if __name__ == "__main__":
    mcp.run()