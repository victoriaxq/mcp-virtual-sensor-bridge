import sys
from pathlib import Path
import pytest

# Permite importar bridge e server diretamente
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from bridge import SensorSimulatorBridge
from server import configure_sensor, read_sensor, advance_simulation, get_sensor_catalog


@pytest.mark.asyncio
async def test_read_and_step_simulation():
    """Verify reading nominal sensor telemetry and advancing simulation ticks."""
    b = SensorSimulatorBridge()
    try:
        res1 = await b.send_command({"cmd": "READ", "sensor_id": "lidar_01"})
        assert res1["ok"] is True
        assert res1["sensor_id"] == "lidar_01"
        assert res1["unit"] == "m"
        assert res1["tick"] == 0

        step_res = await b.send_command({"cmd": "STEP", "steps": 5})
        assert step_res["ok"] is True
        assert step_res["tick"] == 5
    finally:
        await b.stop()


@pytest.mark.asyncio
async def test_frozen_fault_mode_keeps_constant_reading():
    """Verify that setting fault_mode='FROZEN' locks the sensor value across ticks."""
    b = SensorSimulatorBridge()
    try:
        first = await b.send_command({"cmd": "READ", "sensor_id": "temp_01"})
        cfg = await b.send_command(
            {"cmd": "CONFIG", "sensor_id": "temp_01", "fault_mode": "FROZEN"}
        )
        assert cfg["ok"] is True

        await b.send_command({"cmd": "STEP", "steps": 10})
        second = await b.send_command({"cmd": "READ", "sensor_id": "temp_01"})
        assert second["value"] == first["value"]
        assert second["status"] == "FROZEN"
    finally:
        await b.stop()


@pytest.mark.asyncio
async def test_mcp_tools_validation_and_catalog():
    """Verify MCP tool parameter guardrails and resource catalog output."""
    catalog = get_sensor_catalog()
    assert "temp_01" in catalog and "lidar_01" in catalog

    invalid_noise = await configure_sensor("temp_01", noise_stddev=99.0)
    assert invalid_noise["ok"] is False

    invalid_steps = await advance_simulation(steps=0)
    assert invalid_steps["ok"] is False

    valid_read = await read_sensor("imu_01")
    assert valid_read["ok"] is True
    assert valid_read["unit"] == "m/s2"