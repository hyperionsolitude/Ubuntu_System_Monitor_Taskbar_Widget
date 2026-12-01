import sys
import types
import importlib.util
from pathlib import Path

# Mock gi/GTK modules so the module can be imported headlessly.
gi = types.ModuleType("gi")
gi.require_version = lambda *args, **kwargs: None
repo = types.ModuleType("gi.repository")
repo.Gtk = types.SimpleNamespace(Menu=object, MenuItem=object, StatusIcon=object)
repo.AppIndicator3 = types.SimpleNamespace(Indicator=object, IndicatorCategory=object, IndicatorStatus=object)
repo.GLib = types.SimpleNamespace(timeout_add=lambda *a, **k: None)
sys.modules.setdefault("gi", gi)
sys.modules.setdefault("gi.repository", repo)

# Provide a minimal psutil mock if psutil is unavailable.
try:
    import psutil  # noqa: F401
except Exception:
    psutil = types.ModuleType("psutil")
    psutil.cpu_percent = lambda interval=None: 0.0
    psutil.sensors_temperatures = lambda fahrenheit=False: {}
    psutil.virtual_memory = lambda: types.SimpleNamespace(percent=0.0, used=0, total=1)
    sys.modules.setdefault("psutil", psutil)

MODULE_PATH = Path(__file__).resolve().parents[1] / "system_tray_monitor.py"
spec = importlib.util.spec_from_file_location("system_tray_monitor", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_format_bytes_per_sec():
    assert mod.format_bytes_per_sec(8) == "1 B"
    assert mod.format_bytes_per_sec(8 * 1024) == "1.0 KB"


def test_format_rate_compact_and_verbose():
    assert mod.format_rate(500, compact=True) == "500 B"
    assert mod.format_rate(1024, compact=True) == "1.0 K"
    assert mod.format_rate(1024, compact=False) == "1.0 Kb"


def test_format_network_rate_fixed():
    out = mod.format_network_rate_fixed(1536)
    assert out.endswith("KB")
    assert "1.5" in out


def test_format_disk_rate_fixed():
    out = mod.format_disk_rate_fixed(1024 * 1024)
    assert out.endswith("MB")
    assert "1.0" in out


def test_rate_tracker_update_returns_four_rates():
    rt = mod.RateTracker()
    first = rt.update()
    second = rt.update()
    assert len(first) == 4
    assert len(second) == 4
    assert all(isinstance(x, float) for x in second)
