"""Check planner constraints, backtest chronology, and Copilot evidence."""
from fastapi.testclient import TestClient

from tow_and_order.api.main import app


def main() -> None:
    client = TestClient(app)
    for teams, shift in [(1, 90), (3, 180), (5, 240)]:
        response = client.post("/api/patrol-plan", json={"teams": teams, "shift_minutes": shift})
        assert response.status_code == 200, response.text
        plan = response.json()
        assert len(plan["routes"]) == teams
        stops = [stop["name"] for route in plan["routes"] for stop in route["stops"]]
        assert len(stops) == len(set(stops)), "A station was credited twice"
        assert all(route["minutes"] <= shift + 0.1 for route in plan["routes"])
        assert plan["optimized"]["coverage_pct"] >= plan["baseline"]["coverage_pct"]
    assert client.post("/api/patrol-plan", json={"teams": 0}).status_code == 422
    assert client.post("/api/patrol-plan", json={"window": "morning", "shift_minutes": 240}).status_code == 422

    backtest = client.get("/api/backtest").json()
    assert backtest["folds"] >= 1
    assert all(row["cutoff"] < row["test_end"] <= backtest["data_end"] for row in backtest["weekly"])
    assert all(0 <= row["precision_at_k"] <= 1 for row in backtest["weekly"])

    reply = client.post("/api/copilot", json={"question": "Show the top 10 illegal parking zones"}).json()
    assert reply["rows"] and reply["evidence"]["data_end"]
    assert reply["evidence"]["artifacts"] == ["junction_pcis.parquet"]
    assert reply["evidence"]["explore_path"] == "/prioritize"
    print("Planner constraints, backtest chronology, and Copilot evidence passed")


if __name__ == "__main__":
    main()
