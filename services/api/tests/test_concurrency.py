"""Re-plans must not block the event loop, and concurrent reports must not corrupt plan_version."""

import asyncio
import time

import httpx

from app.main import app


def test_state_stays_responsive_during_replan(monkeypatch):
    monkeypatch.setenv("SOLVER_TIME_LIMIT_S", "1.5")

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            await c.post("/demo/reset", json={"with_incidents": True, "dispatch": False})
            done: dict[str, float] = {}

            async def timed(name, coro):
                r = await coro
                done[name] = time.perf_counter()
                return r

            dispatch = asyncio.create_task(timed("dispatch", c.post("/dispatch", json={})))
            await asyncio.sleep(0.05)
            state = asyncio.create_task(timed("state", c.get("/state")))
            r_state, _ = await asyncio.gather(state, dispatch)
            return r_state.status_code, done

    status, done = asyncio.run(run())
    assert status == 200
    # /state must not wait for the ~1.5 s OR-Tools solve to finish
    assert done["state"] < done["dispatch"] - 0.8, done


def test_concurrent_reports_get_unique_plan_versions():
    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            await c.post("/demo/reset", json={"with_incidents": False})
            v0 = (await c.get("/state")).json()["plan"]["plan_version"]
            reqs = [c.post("/report", data={"text": f"{n} log chhat par", "lat": "30.962", "lng": str(74.455 + n / 1000)}) for n in range(2, 6)]
            res = await asyncio.gather(*reqs)
            versions = sorted(r.json()["plan"]["plan_version"] for r in res)
            final = (await c.get("/state")).json()
            return v0, versions, final

    v0, versions, final = asyncio.run(run())
    assert versions == list(range(v0 + 1, v0 + 5))
    assert final["plan"]["plan_version"] == v0 + 4
    assert len(final["incidents"]) == 4
