# Virtual Sensor Simulation Bridge (MCP + C++17)

A lightweight, low-latency **Model Context Protocol (MCP)** server in Python bridged via asynchronous JSON-lines Inter-Process Communication (IPC) to a real-time **C++17 virtual physical sensor engine**.

Built to demonstrate how LLM agents can safely inspect, step, and inject faults into deterministic physics/sensor simulations through structured tool and resource interfaces.

---

## Architecture

```text
┌───────────────────────────┐       JSON-RPC (stdio / SSE)       ┌────────────────────────────┐
│   AI Agent / MCP Client   │ ◄────────────────────────────────► │  Python MCPServer (SDK v2) │
│ (Claude / MCP Inspector)  │                                    │  • Tools & Resources       │
└───────────────────────────┘                                    │  • Input Validation        │
                                                                 └─────────────┬──────────────┘
                                                                               │
                                                                    Async Subprocess Pipes
                                                                    (Compact JSON-lines IPC)
                                                                               │
                                                                               ▼
                                                                 ┌────────────────────────────┐
                                                                 │  C++17 Sensor Simulator    │
                                                                 │  • Deterministic Clock     │
                                                                 │  • Gaussian Noise Engine   │
                                                                 │  • Fault Injection (FROZEN)│
                                                                 └────────────────────────────┘
```

### Exposed MCP Capabilities
- **Resource (`sensors://catalog`)**: Exposes nominal operating ranges, units, and default noise profiles for all simulated hardware channels (`temp_01`, `lidar_01`, `imu_01`).
- **Tool `read_sensor(sensor_id)`**: Fetches real-time telemetry (`value`, `unit`, `status`, `tick`) from the C++ simulation engine.
- **Tool `configure_sensor(sensor_id, noise_stddev, fault_mode)`**: Dynamically updates sensor Gaussian noise or injects fault states (`HEALTHY`, `NOISY`, `FROZEN`) with strict boundary validation.
- **Tool `advance_simulation(steps)`**: Advances the deterministic C++ simulation clock by `N` discrete ticks (`1 <= steps <= 1000`).

---

## Project Structure

```text
mcp-virtual-sensor-bridge/
├── cpp/
│   └── sensor_sim.cpp       # Standalone C++17 virtual sensor & physics clock binary
├── python/
│   ├── __init__.py
│   ├── bridge.py            # Async subprocess manager & JSON-lines IPC client
│   └── server.py            # MCPServer exposing tools & resources
├── tests/
│   └── test_bridge.py       # Async pytest suite covering IPC, fault injection & guardrails
├── requirements.txt
└── README.md
```

---

## Quickstart

### 1. Compile the C++17 Simulator
```bash
g++ -std=c++17 -O2 cpp/sensor_sim.cpp -o cpp/sensor_sim
```

### 2. Set Up the Python Environment (Python 3.10+)
```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the Automated Test Suite
```bash
pytest -v
```

### 4. Launch with the MCP Inspector
```bash
mcp dev python/server.py
```
Open the local URL printed in your terminal (typically `http://localhost:6274`), click **Connect**, and invoke `read_sensor`, `configure_sensor`, or `advance_simulation` directly from the UI.

---

## Engineering Highlights
- **Zero External C++ Dependencies**: The simulation engine relies solely on the C++17 standard library (`<random>`, `<cmath>`, `<iostream>`) for instant portability across Linux and macOS.
- **Concurrency & Process Safety**: `SensorSimulatorBridge` uses `asyncio.Lock` to serialize pipe I/O, enforces read timeouts, and automatically respawns the C++ worker if an unexpected termination occurs.
- **Compact Wire Protocol**: Enforces whitespace-free JSON serialization (`separators=(",", ":")`) over `stdin`/`stdout` pipes for minimal IPC overhead.