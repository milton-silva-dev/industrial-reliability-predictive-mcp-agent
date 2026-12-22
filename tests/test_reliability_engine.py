import sqlite3

import pytest

from reliability_predictive_engine import (
    ASSETS,
    ReliabilityEngine,
    calculate_mtbf,
    calculate_mttr,
    calculate_oee,
)


def test_project_contains_eight_critical_industrial_assets():
    assert len(ASSETS) == 8
    names = {asset["name"] for asset in ASSETS}
    assert {
        "Linha de envase",
        "Extrusora",
        "Caldeira a vapor",
        "Compressor centrifugo",
        "Chiller industrial",
        "Paletizador robotico",
        "Bomba centrifuga",
        "Reator de mistura",
    } == names


def test_oee_calculation():
    assert calculate_oee(0.9, 0.95, 0.99) == pytest.approx(84.645)
    assert calculate_oee(1.0, 1.0, 1.0) == 100.0


def test_mtbf_and_mttr_calculations():
    assert calculate_mtbf(1000.0, 4) == 250.0
    assert calculate_mtbf(1000.0, 0) == 1000.0
    assert calculate_mttr(36.0, 3) == 12.0
    assert calculate_mttr(36.0, 0) == 0.0


def test_engine_is_deterministic_and_generates_complete_report(tmp_path):
    engine = ReliabilityEngine(tmp_path)
    report = engine.run()

    assert report["asset_count"] == 8
    assert len(report["assets"]) == 8
    assert engine.report_path.exists()
    assert engine.dashboard_path.exists()
    assert engine.db_path.exists()
    assert "Confiabilidade Industrial" in engine.dashboard_path.read_text(encoding="utf-8")


def test_engine_results_are_deterministic(tmp_path):
    first = ReliabilityEngine(tmp_path / "first").run()
    second = ReliabilityEngine(tmp_path / "second").run()
    assert first["assets"] == second["assets"]


def test_database_has_expected_tables(tmp_path):
    engine = ReliabilityEngine(tmp_path)
    engine.run()
    with sqlite3.connect(engine.db_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
    assert {"asset_telemetry", "asset_analysis", "maintenance_work_orders", "audit_events"} <= tables


def test_unknown_asset_is_rejected(tmp_path):
    engine = ReliabilityEngine(tmp_path)
    with pytest.raises(ValueError, match="Ativo desconhecido"):
        engine.analyze_asset_telemetry("INVALID")


def test_emergency_work_order_for_critical_asset_requires_signoff(tmp_path):
    engine = ReliabilityEngine(tmp_path)
    work_order = engine.generate_maintenance_work_order(
        "AST-001", "Parada emergencial da linha", emergency=True
    )
    assert work_order["work_order_id"] == "OM-AST-001"
    assert work_order["human_signoff_required"] is True
    assert work_order["status"] == "AGUARDANDO_APROVACAO"
