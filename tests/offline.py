"""Offline tests with small stand-ins for aiohttp and Home Assistant. Run: python3 tests/offline.py"""
import asyncio, importlib, json, pathlib, sys, types, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "custom_components"))


class _Any(type):
    def __getattr__(cls, k):
        return k


def mod(name, **kw):
    m = types.ModuleType(name)
    m.__dict__.update(kw)
    sys.modules[name] = m
    return m


class ClientError(Exception):
    pass


class Flow:
    def __init_subclass__(cls, **kw):
        pass

    async def async_set_unique_id(self, u):
        pass

    def _abort_if_unique_id_configured(self):
        pass

    def async_create_entry(self, **kw):
        return {"type": "create", **kw}

    def async_show_form(self, **kw):
        return {"type": "form", **kw}


class Generic:
    def __class_getitem__(cls, k):
        return cls


class Coordinator(Generic):
    def __init__(self, hass, log, name, update_interval):
        self.data = None


class CoordinatorEntity(Generic):
    available = True

    def __init__(self, c):
        self.coordinator = c


class UpdateFailed(Exception):
    pass


class Dummy(metaclass=_Any):
    def __init__(self, *a, **k):
        pass


mod("aiohttp", ClientError=ClientError, ClientSession=object, ClientTimeout=lambda total: total)
mod("voluptuous", Schema=lambda x: x, Required=lambda k, default=None: k)
mod("homeassistant")
mod("homeassistant.config_entries", ConfigEntry=object, ConfigFlow=Flow, ConfigFlowResult=dict, OptionsFlow=Flow)
mod("homeassistant.const", Platform=Dummy, PERCENTAGE="%")
mod("homeassistant.core", HomeAssistant=object, callback=lambda f: f)
mod("homeassistant.helpers")
mod("homeassistant.helpers.aiohttp_client", async_get_clientsession=lambda hass: hass)
mod("homeassistant.helpers.update_coordinator", DataUpdateCoordinator=Coordinator, UpdateFailed=UpdateFailed, CoordinatorEntity=CoordinatorEntity)
mod("homeassistant.helpers.device_registry", DeviceEntryType=Dummy, DeviceInfo=dict)
mod("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
mod("homeassistant.components")
mod("homeassistant.components.sensor", SensorEntity=type("SensorEntity", (), {}), SensorStateClass=Dummy)

const = importlib.import_module("web3coverage.const")
flow = importlib.import_module("web3coverage.config_flow")
coord = importlib.import_module("web3coverage.coordinator")
sensor = importlib.import_module("web3coverage.sensor")


class Resp:
    def __init__(self, status, text):
        self.status, self._t = status, text

    async def text(self):
        return self._t


class Session:
    """Stands in for both hass and the aiohttp session."""

    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def post(self, url, json=None, headers=None, timeout=None):
        s = self

        class Ctx:
            async def __aenter__(self):
                s.calls.append(json["params"])
                r = s.reply(json["params"])
                if isinstance(r, BaseException):
                    raise r
                return r

            async def __aexit__(self, *a):
                return False

        return Ctx()


def good(params):
    if params["name"] == "get_market_overview":
        d = {"fear_greed_index": 12, "total_market_cap_usd": 1, "btc_dominance_pct": 2}
    else:
        known = {"BTC": 45332.5, "SHIB": 4.916e-06, "DOGE": 0.04807}
        syms = params["arguments"]["symbols"]
        d = {"coins": [{"symbol": x, "price_usd": known[x], "url": "https://web3coverage.com/en/coin/x?utm_source=mcp"} for x in syms if x in known],
             "not_found": [x for x in syms if x not in known]}
    return Resp(200, json.dumps({"result": {"structuredContent": d}}))


BAD = {"timeout": lambda p: asyncio.TimeoutError(), "html": lambda p: Resp(200, "{broken"), "429": lambda p: Resp(429, ""),
       "500": lambda p: Resp(500, ""), "net": lambda p: ClientError("dns"), "list": lambda p: Resp(200, "[1]")}


class T(unittest.TestCase):
    def submit(self, reply, symbols="BTC"):
        f = flow.Web3coverageConfigFlow()
        f.hass = Session(reply)
        return asyncio.run(f.async_step_user({"symbols": symbols}))

    def test_setup_ok(self):
        self.assertEqual(self.submit(good)["type"], "create")

    def test_setup_failures_show_cannot_connect(self):
        for name, r in BAD.items():
            with self.subTest(name):
                self.assertEqual(self.submit(r).get("errors"), {"base": "cannot_connect"})

    def test_all_symbols_unknown(self):
        self.assertEqual(self.submit(good, "XYZQ").get("errors"), {"symbols": "unknown_symbols"})

    def test_updates_fail_cleanly(self):
        for name, r in BAD.items():
            with self.subTest(name):
                c = coord.Web3coverageCoordinator(Session(r), ["BTC"])
                with self.assertRaises(UpdateFailed):
                    asyncio.run(c._async_update_data())

    def test_precision_of_small_prices(self):
        c = coord.Web3coverageCoordinator(Session(good), ["BTC", "SHIB", "DOGE", "NONE"])
        c.data = asyncio.run(c._async_update_data())
        e = types.SimpleNamespace(entry_id="1")
        got = {s: sensor.CoinPriceSensor(c, e, s)._attr_suggested_display_precision for s in c.symbols}
        self.assertEqual(got, {"BTC": 2, "SHIB": 9, "DOGE": 5, "NONE": 2})

    def test_translations_cover_errors(self):
        for f in ("strings.json", "translations/en.json"):
            d = json.loads((ROOT / "custom_components/web3coverage" / f).read_text())
            for part in ("config", "options"):
                self.assertIn("unknown_symbols", d[part]["error"], f)

    def test_minimum_version_has_options_config_entry(self):
        v = json.loads((ROOT / "hacs.json").read_text())["homeassistant"]
        self.assertGreaterEqual(tuple(map(int, v.split("."))), (2024, 12, 0))


unittest.main(verbosity=1)
