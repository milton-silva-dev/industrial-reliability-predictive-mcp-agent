"""Deterministic industrial reliability and predictive maintenance engine."""

from __future__ import annotations

import json
import random
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Optional


ASSETS = [
    {"asset_id": "AST-001", "name": "Linha de envase", "type": "Linha de producao", "critical": True,
     "temperature_limit_c": 55.0, "vibration_limit_mm_s": 7.0},
    {"asset_id": "AST-002", "name": "Extrusora", "type": "Extrusora", "critical": True,
     "temperature_limit_c": 180.0, "vibration_limit_mm_s": 8.0},
    {"asset_id": "AST-003", "name": "Caldeira a vapor", "type": "Caldeira", "critical": True,
     "temperature_limit_c": 220.0, "vibration_limit_mm_s": 6.0},
    {"asset_id": "AST-004", "name": "Compressor centrifugo", "type": "Compressao", "critical": True,
     "temperature_limit_c": 95.0, "vibration_limit_mm_s": 9.0},
    {"asset_id": "AST-005", "name": "Chiller industrial", "type": "Refrigeracao", "critical": False,
     "temperature_limit_c": 48.0, "vibration_limit_mm_s": 7.5},
    {"asset_id": "AST-006", "name": "Paletizador robotico", "type": "Robotica", "critical": False,
     "temperature_limit_c": 65.0, "vibration_limit_mm_s": 5.5},
    {"asset_id": "AST-007", "name": "Bomba centrifuga", "type": "Transferencia", "critical": True,
     "temperature_limit_c": 80.0, "vibration_limit_mm_s": 8.5},
    {"asset_id": "AST-008", "name": "Reator de mistura", "type": "Processo", "critical": True,
     "temperature_limit_c": 110.0, "vibration_limit_mm_s": 6.5},
]

ASSET_BY_ID = {asset["asset_id"]: asset for asset in ASSETS}


def _clamp(value: float, minimum: float = 0.0, maximum: float = 100.0) -> float:
    return max(minimum, min(maximum, value))


def calculate_oee(availability: float, performance: float, quality: float) -> float:
    """Calculate OEE as availability x performance x quality, as a 0-100 percentage."""
    values = (_clamp(availability, 0, 1), _clamp(performance, 0, 1), _clamp(quality, 0, 1))
    return round(values[0] * values[1] * values[2] * 100.0, 3)


def calculate_mtbf(operating_hours: float, failure_count: int) -> float:
    """Calculate mean time between failures in hours."""
    if failure_count <= 0:
        return round(max(operating_hours, 0.0), 2)
    return round(max(operating_hours, 0.0) / failure_count, 2)


def calculate_mttr(repair_hours: float, repair_count: int) -> float:
    """Calculate mean time to repair in hours."""
    if repair_count <= 0:
        return 0.0
    return round(max(repair_hours, 0.0) / repair_count, 2)


def risk_level(score: float) -> str:
    score = _clamp(score)
    if score >= 80:
        return "critico"
    if score >= 60:
        return "alto"
    if score >= 35:
        return "moderado"
    return "baixo"


def predict_failure_risk(
    vibration_mm_s: float,
    temperature_c: float,
    vibration_limit_mm_s: float,
    temperature_limit_c: float,
    oee_percent: float,
) -> dict:
    """Return deterministic degradation and unplanned-stop risk."""
    vibration_ratio = max(0.0, vibration_mm_s / vibration_limit_mm_s)
    temperature_ratio = max(0.0, temperature_c / temperature_limit_c)
    vibration_score = _clamp((vibration_ratio - 0.55) / 0.45 * 100)
    thermal_score = _clamp((temperature_ratio - 0.55) / 0.45 * 100)
    oee_score = _clamp((85.0 - oee_percent) / 35.0 * 100)
    score = round(vibration_score * 0.40 + thermal_score * 0.35 + oee_score * 0.25, 2)
    level = risk_level(score)
    return {
        "risk_score": score,
        "risk_level": level,
        "vibration_degradation_percent": round(vibration_score, 2),
        "thermal_degradation_percent": round(thermal_score, 2),
        "oee_loss_contribution_percent": round(oee_score, 2),
    }


@dataclass
class AssetAnalysis:
    asset_id: str
    name: str
    asset_type: str
    critical: bool
    temperature_c: float
    vibration_mm_s: float
    availability: float
    performance: float
    quality: float
    oee_percent: float
    mtbf_hours: float
    mttr_hours: float
    failure_count: int
    repair_count: int
    risk_score: float
    risk_level: str
    vibration_degradation_percent: float
    thermal_degradation_percent: float
    oee_loss_contribution_percent: float


class ReliabilityEngine:
    """Generate telemetry, deterministic KPIs, SQLite records and an HTML dashboard."""

    def __init__(self, base_dir: Optional[Path | str] = None) -> None:
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent
        self.data_dir = self.base_dir / "data"
        self.db_path = self.data_dir / "industrial_reliability.db"
        self.report_path = self.data_dir / "reliability_report.json"
        self.dashboard_path = self.base_dir / "painel_confiabilidade_industrial.html"

    def generate_asset_telemetry(self, asset: dict) -> dict:
        index = ASSETS.index(asset)
        rng = random.Random(f"industrial-{asset['asset_id']}")
        temperature_limit = asset["temperature_limit_c"]
        vibration_limit = asset["vibration_limit_mm_s"]
        temperature = round(temperature_limit * (0.68 + rng.random() * 0.24), 2)
        vibration = round(vibration_limit * (0.55 + rng.random() * 0.38), 2)
        availability = round(rng.uniform(0.84, 0.98), 4)
        performance = round(rng.uniform(0.82, 0.97), 4)
        quality = round(rng.uniform(0.90, 0.995), 4)
        operating_hours = round(rng.uniform(680.0, 950.0), 2)
        failure_count = rng.randint(2, 8)
        repair_hours = round(rng.uniform(12.0, 36.0), 2)
        repair_count = rng.randint(2, failure_count)
        return {
            "asset_id": asset["asset_id"],
            "asset_name": asset["name"],
            "asset_type": asset["type"],
            "critical": asset["critical"],
            "temperature_c": temperature,
            "vibration_mm_s": vibration,
            "temperature_limit_c": temperature_limit,
            "vibration_limit_mm_s": vibration_limit,
            "availability": availability,
            "performance": performance,
            "quality": quality,
            "operating_hours": operating_hours,
            "failure_count": failure_count,
            "repair_hours": repair_hours,
            "repair_count": repair_count,
            "_index": index,
        }

    def analyze_asset(self, telemetry: dict) -> AssetAnalysis:
        asset = ASSET_BY_ID[telemetry["asset_id"]]
        oee = calculate_oee(
            telemetry["availability"], telemetry["performance"], telemetry["quality"]
        )
        mtbf = calculate_mtbf(telemetry["operating_hours"], telemetry["failure_count"])
        mttr = calculate_mttr(telemetry["repair_hours"], telemetry["repair_count"])
        risk = predict_failure_risk(
            telemetry["vibration_mm_s"],
            telemetry["temperature_c"],
            telemetry["vibration_limit_mm_s"],
            telemetry["temperature_limit_c"],
            oee,
        )
        return AssetAnalysis(
            asset_id=asset["asset_id"],
            name=asset["name"],
            asset_type=asset["type"],
            critical=asset["critical"],
            temperature_c=telemetry["temperature_c"],
            vibration_mm_s=telemetry["vibration_mm_s"],
            availability=telemetry["availability"],
            performance=telemetry["performance"],
            quality=telemetry["quality"],
            oee_percent=oee,
            mtbf_hours=mtbf,
            mttr_hours=mttr,
            failure_count=telemetry["failure_count"],
            repair_count=telemetry["repair_count"],
            risk_score=risk["risk_score"],
            risk_level=risk["risk_level"],
            vibration_degradation_percent=risk["vibration_degradation_percent"],
            thermal_degradation_percent=risk["thermal_degradation_percent"],
            oee_loss_contribution_percent=risk["oee_loss_contribution_percent"],
        )

    def analyze_asset_telemetry(self, asset_id: Optional[str] = None) -> list[dict]:
        """Analyze one asset or all assets; public MCP-compatible interface."""
        selected = ASSETS
        if asset_id:
            if asset_id not in ASSET_BY_ID:
                raise ValueError(f"Ativo desconhecido: {asset_id}")
            selected = [ASSET_BY_ID[asset_id]]
        analyses = [
            asdict(self.analyze_asset(self.generate_asset_telemetry(asset)))
            for asset in selected
        ]
        return analyses

    def predict_asset_failure_risk(self, asset_id: str) -> dict:
        analyses = self.analyze_asset_telemetry(asset_id)
        if not analyses:
            raise ValueError(f"Ativo desconhecido: {asset_id}")
        return analyses[0]

    def generate_maintenance_work_order(
        self,
        asset_id: str,
        description: Optional[str] = None,
        emergency: bool = False,
    ) -> dict:
        if asset_id not in ASSET_BY_ID:
            raise ValueError(f"Ativo desconhecido: {asset_id}")
        asset = ASSET_BY_ID[asset_id]
        analysis = self.predict_asset_failure_risk(asset_id)
        human_signoff_required = bool(
            emergency and (asset["critical"] or analysis["risk_level"] == "critico")
        )
        return {
            "work_order_id": f"OM-{asset_id}",
            "asset_id": asset_id,
            "asset_name": asset["name"],
            "description": description or "Inspecao preditiva e intervencao programada",
            "priority": "EMERGENCIAL" if emergency else ("ALTA" if analysis["risk_level"] in ("alto", "critico") else "NORMAL"),
            "risk_score": analysis["risk_score"],
            "risk_level": analysis["risk_level"],
            "human_signoff_required": human_signoff_required,
            "status": "AGUARDANDO_APROVACAO" if human_signoff_required else "ABERTA",
        }

    def generate_work_order(
        self,
        asset_id: str,
        description: Optional[str] = None,
        emergency: bool = False,
    ) -> dict:
        """Short compatibility alias for generate_maintenance_work_order."""
        return self.generate_maintenance_work_order(asset_id, description, emergency)

    def initialize_database(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS asset_telemetry (
                    asset_id TEXT PRIMARY KEY,
                    asset_name TEXT NOT NULL,
                    temperature_c REAL NOT NULL,
                    vibration_mm_s REAL NOT NULL,
                    availability REAL NOT NULL,
                    performance REAL NOT NULL,
                    quality REAL NOT NULL,
                    operating_hours REAL NOT NULL,
                    failure_count INTEGER NOT NULL,
                    repair_hours REAL NOT NULL,
                    repair_count INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS asset_analysis (
                    asset_id TEXT PRIMARY KEY,
                    oee_percent REAL NOT NULL,
                    mtbf_hours REAL NOT NULL,
                    mttr_hours REAL NOT NULL,
                    risk_score REAL NOT NULL,
                    risk_level TEXT NOT NULL,
                    vibration_degradation_percent REAL NOT NULL,
                    thermal_degradation_percent REAL NOT NULL,
                    oee_loss_contribution_percent REAL NOT NULL,
                    analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS maintenance_work_orders (
                    work_order_id TEXT PRIMARY KEY,
                    asset_id TEXT NOT NULL,
                    description TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    risk_level TEXT NOT NULL,
                    human_signoff_required INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    asset_id TEXT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def persist(self, analyses: Iterable[dict]) -> None:
        analyses = list(analyses)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("DELETE FROM asset_telemetry")
            connection.execute("DELETE FROM asset_analysis")
            for analysis in analyses:
                telemetry = self.generate_asset_telemetry(ASSET_BY_ID[analysis["asset_id"]])
                connection.execute(
                    """
                    INSERT INTO asset_telemetry (
                        asset_id, asset_name, temperature_c, vibration_mm_s,
                        availability, performance, quality, operating_hours,
                        failure_count, repair_hours, repair_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        analysis["asset_id"], analysis["name"], analysis["temperature_c"],
                        analysis["vibration_mm_s"], analysis["availability"],
                        analysis["performance"], analysis["quality"],
                        telemetry["operating_hours"], analysis["failure_count"],
                        telemetry["repair_hours"], analysis["repair_count"],
                    ),
                )
                connection.execute(
                    """
                    INSERT INTO asset_analysis (
                        asset_id, oee_percent, mtbf_hours, mttr_hours, risk_score,
                        risk_level, vibration_degradation_percent,
                        thermal_degradation_percent, oee_loss_contribution_percent
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        analysis["asset_id"], analysis["oee_percent"], analysis["mtbf_hours"],
                        analysis["mttr_hours"], analysis["risk_score"], analysis["risk_level"],
                        analysis["vibration_degradation_percent"],
                        analysis["thermal_degradation_percent"],
                        analysis["oee_loss_contribution_percent"],
                    ),
                )

    def write_report(self, analyses: list[dict]) -> dict:
        report = {
            "generated_by": "Industrial Reliability & Predictive Maintenance MCP Agent",
            "asset_count": len(analyses),
            "assets": analyses,
            "fleet_summary": {
                "average_oee_percent": round(
                    sum(item["oee_percent"] for item in analyses) / len(analyses), 2
                ),
                "average_mtbf_hours": round(
                    sum(item["mtbf_hours"] for item in analyses) / len(analyses), 2
                ),
                "average_mttr_hours": round(
                    sum(item["mttr_hours"] for item in analyses) / len(analyses), 2
                ),
                "assets_at_high_or_critical_risk": sum(
                    item["risk_level"] in ("alto", "critico") for item in analyses
                ),
            },
        }
        self.report_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return report

    def write_dashboard(self, report: dict) -> None:
        rows = []
        for asset in report["assets"]:
            badge = asset["risk_level"]
            rows.append(
                "<tr>"
                f"<td>{asset['name']}</td>"
                f"<td>{asset['asset_id']}</td>"
                f"<td>{asset['oee_percent']:.2f}%</td>"
                f"<td>{asset['mtbf_hours']:.2f} h</td>"
                f"<td>{asset['mttr_hours']:.2f} h</td>"
                f"<td>{asset['temperature_c']:.2f} C</td>"
                f"<td>{asset['vibration_mm_s']:.2f} mm/s</td>"
                f"<td><span class=\"badge {badge}\">{badge.upper()}</span></td>"
                f"<td>{asset['risk_score']:.2f}</td>"
                "</tr>"
            )
        summary = report["fleet_summary"]
        html = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Confiabilidade Industrial</title>
  <style>
    :root {{ color-scheme: dark; --bg:#0b1220; --panel:#121d2e; --line:#263650; --text:#e5edf7; --muted:#96a7bc; }}
    body {{ margin:0; background:var(--bg); color:var(--text); font-family:Segoe UI,Arial,sans-serif; }}
    main {{ max-width:1400px; margin:auto; padding:32px; }}
    h1 {{ margin-bottom:6px; }} .muted {{ color:var(--muted); }}
    .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin:24px 0; }}
    .card {{ background:var(--panel); border:1px solid var(--line); border-radius:10px; padding:18px; }}
    .card strong {{ display:block; font-size:28px; margin-top:8px; }}
    table {{ width:100%; border-collapse:collapse; background:var(--panel); }}
    th,td {{ border:1px solid var(--line); padding:10px; text-align:left; }}
    th {{ background:#18283d; }} tr:nth-child(even) {{ background:#101a29; }}
    .badge {{ border-radius:999px; padding:4px 8px; font-size:12px; }}
    .baixo {{ background:#166534; }} .moderado {{ background:#854d0e; }}
    .alto {{ background:#9a3412; }} .critico {{ background:#991b1b; }}
  </style>
</head>
<body><main>
  <h1>Painel de Confiabilidade Industrial</h1>
  <p class="muted">Monitoramento deterministico de ativos e risco de parada nao planejada</p>
  <section class="cards">
    <article class="card">OEE medio<strong>{summary['average_oee_percent']:.2f}%</strong></article>
    <article class="card">MTBF medio<strong>{summary['average_mtbf_hours']:.2f} h</strong></article>
    <article class="card">MTTR medio<strong>{summary['average_mttr_hours']:.2f} h</strong></article>
    <article class="card">Risco alto/critico<strong>{summary['assets_at_high_or_critical_risk']}</strong></article>
  </section>
  <table><thead><tr><th>Ativo</th><th>ID</th><th>OEE</th><th>MTBF</th><th>MTTR</th><th>Temperatura</th><th>Vibracao</th><th>Risco</th><th>Score</th></tr></thead>
  <tbody>{''.join(rows)}</tbody></table>
</main></body></html>
"""
        self.dashboard_path.write_text(html, encoding="utf-8")

    def run(self) -> dict:
        self.initialize_database()
        analyses = self.analyze_asset_telemetry()
        self.persist(analyses)
        report = self.write_report(analyses)
        self.write_dashboard(report)
        return report


def main() -> None:
    report = ReliabilityEngine().run()
    print(
        json.dumps(
            {
                "assets": report["asset_count"],
                "fleet_summary": report["fleet_summary"],
                "database": "data/industrial_reliability.db",
                "report": "data/reliability_report.json",
                "dashboard": "painel_confiabilidade_industrial.html",
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
