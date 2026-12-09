import asyncio
import json
from pathlib import Path
from typing import Any


class SensorSimulatorBridge:
    """Async client-server bridge managing the C++ sensor simulator subprocess via JSON-lines IPC."""

    def __init__(self, binary_path: str | Path | None = None, timeout: float = 2.0):
        default_bin = Path(__file__).resolve().parent.parent / "cpp" / "sensor_sim"
        self.binary_path = Path(binary_path) if binary_path else default_bin
        self.timeout = timeout
        self._process: asyncio.subprocess.Process | None = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        if self._process is not None and self._process.returncode is None:
            return
        if not self.binary_path.exists():
            raise FileNotFoundError(
                f"C++ simulator binary not found at {self.binary_path}. "
                "Compile it first with: g++ -std=c++17 -O2 cpp/sensor_sim.cpp -o cpp/sensor_sim"
            )
        self._process = await asyncio.create_subprocess_exec(
            str(self.binary_path),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

    async def stop(self) -> None:
        if self._process is not None and self._process.returncode is None:
            self._process.terminate()
            await self._process.wait()
        self._process = None

    async def send_command(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Sends a single JSON command line to the C++ simulator and awaits the JSON response."""
        async with self._lock:
            if self._process is None or self._process.returncode is not None:
                await self.start()

            assert self._process is not None
            assert self._process.stdin is not None
            assert self._process.stdout is not None

            raw_request = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
            self._process.stdin.write(raw_request)
            await self._process.stdin.drain()

            try:
                raw_response = await asyncio.wait_for(
                    self._process.stdout.readline(), timeout=self.timeout
                )
            except asyncio.TimeoutError as exc:
                await self.stop()
                raise RuntimeError("C++ simulator timed out waiting for response.") from exc

            if not raw_response:
                await self.stop()
                raise RuntimeError("C++ simulator closed stdout unexpectedly.")

            return json.loads(raw_response.decode("utf-8").strip())