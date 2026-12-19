from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


router = APIRouter(prefix="/phase3", tags=["Phase 3"])
monitoring_history: dict[str, list[dict[str, Any]]] = {}


class Influencer(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    trust_score: float | None = Field(default=None, ge=0, le=100)
    audience_quality: float | None = Field(default=None, ge=0, le=100)
    interest_relevance: float | None = Field(default=None, ge=0, le=100)
    geographic_consistency: float | None = Field(default=None, ge=0, le=100)
    engagement_authenticity: float | None = Field(default=None, ge=0, le=100)
    campaign_compliance: float | None = Field(default=None, ge=0, le=100)
    evidence: list[str] = Field(default_factory=list)


class ComparisonRequest(BaseModel):
    influencers: list[Influencer] = Field(min_length=2, max_length=10)


class RecommendationRequest(BaseModel):
    interests: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    influencers: list[Influencer]


class MonitoringRequest(BaseModel):
    influencer: str = Field(min_length=1)
    metrics: dict[str, float]


class CampaignRequest(BaseModel):
    requirements: list[str]
    deliverables: list[dict[str, Any]]
    deadline: str | None = None
    actual_performance: float | None = None
    expected_performance: float | None = None


@router.post("/compare")
def compare(req: ComparisonRequest):
    dimensions = ("trust_score", "audience_quality", "interest_relevance", "geographic_consistency",
                  "engagement_authenticity", "campaign_compliance")
    rows = []
    for item in req.influencers:
        values = [getattr(item, name) for name in dimensions]
        available = [value for value in values if value is not None]
        rows.append({
            "name": item.name,
            "dimensions": {name: getattr(item, name) for name in dimensions},
            "available_average": round(sum(available) / len(available), 1) if available else None,
            "evidence": item.evidence,
        })
    ranked = sorted(rows, key=lambda row: row["available_average"] or -1, reverse=True)
    leader = ranked[0] if ranked else None
    return {
        "status": "comparison",
        "rows": rows,
        "ranking": [{"name": row["name"], "available_average": row["available_average"]} for row in ranked],
        "recommendation": (f"{leader['name']} has the strongest available average across supplied dimensions."
                           if leader and leader["available_average"] is not None
                           else "Insufficient complete evidence for an evidence-based recommendation."),
        "limitations": ["Only supplied dimensions contribute.", "Missing values are not scored as poor performance."],
    }


@router.post("/recommend")
def recommend(req: RecommendationRequest):
    wanted_interests = {item.lower() for item in req.interests}
    wanted_locations = {item.lower() for item in req.locations}
    recommendations = []
    for influencer in req.influencers:
        trust = influencer.trust_score or 0
        interest = influencer.interest_relevance or 0
        geo = influencer.geographic_consistency or 0
        score = trust * .4 + interest * .35 + geo * .25
        reasons = []
        if influencer.interest_relevance is not None:
            reasons.append(f"Supplied interest relevance is {interest:.1f}/100")
        if influencer.geographic_consistency is not None:
            reasons.append(f"Supplied geographic consistency is {geo:.1f}/100")
        if influencer.trust_score is not None:
            reasons.append(f"Supplied trust indicator is {trust:.1f}/100")
        if wanted_interests:
            reasons.append(f"Requested interests: {', '.join(sorted(wanted_interests))}")
        if wanted_locations:
            reasons.append(f"Requested locations: {', '.join(sorted(wanted_locations))}")
        recommendations.append({"name": influencer.name, "recommendation_score": round(score, 1), "why": reasons,
                                "limitations": ["Campaign requirements and source data should be independently validated.",
                                                "Missing values are not treated as negative evidence."]})
    recommendations.sort(key=lambda item: item["recommendation_score"], reverse=True)
    return {"status": "recommendations", "recommendations": recommendations}


@router.post("/campaign-analytics")
def campaign_analytics(req: CampaignRequest):
    if not req.requirements:
        return {"status": "insufficient_data", "compliance_score": None,
                "delivery_report": [], "alerts": [], "deadline_status": "Unknown"}
    delivered = {str(item.get("name", "")).lower() for item in req.deliverables if item.get("delivered") is True}
    required = {item.lower() for item in req.requirements}
    report = [{"requirement": item, "delivered": item.lower() in delivered} for item in req.requirements]
    compliance = round(len(delivered.intersection(required)) / len(required) * 100, 1)
    alerts = []
    if compliance < 100:
        alerts.append("Not all promised deliverables are marked delivered")
    if req.actual_performance is not None and req.expected_performance not in (None, 0):
        variance = (req.actual_performance - req.expected_performance) / req.expected_performance * 100
        if abs(variance) >= 50:
            alerts.append(f"Performance differs from expectation by {variance:.1f}%")
    return {"status": "analysis", "compliance_score": compliance, "delivery_report": report,
            "alerts": alerts, "deadline_status": "Deadline monitoring requires a validated due date and current time",
            "disclaimer": "Based only on submitted campaign records."}


@router.post("/monitoring/snapshot")
def monitoring_snapshot(req: MonitoringRequest):
    snapshot = {"timestamp": datetime.now(timezone.utc).isoformat(), "metrics": req.metrics}
    monitoring_history.setdefault(req.influencer, []).append(snapshot)
    monitoring_history[req.influencer] = monitoring_history[req.influencer][-100:]
    alerts = []
    history = monitoring_history[req.influencer]
    if len(history) >= 2:
        previous = history[-2]["metrics"]
        for key, value in req.metrics.items():
            old = previous.get(key)
            if isinstance(old, (int, float)) and old != 0 and abs(value-old)/abs(old) >= .25:
                alerts.append(f"{key} changed by more than 25% from the prior authorized snapshot")
    return {"status": "recorded", "timestamp": snapshot["timestamp"], "alerts": alerts}


@router.get("/monitoring/{influencer}")
def monitoring_history_view(influencer: str):
    return {"status": "history", "influencer": influencer,
            "history": monitoring_history.get(influencer, [])}


@router.post("/report/pdf")
def pdf_report(payload: dict):
    if not isinstance(payload, dict):
        raise HTTPException(400, "Report payload must be an object")
    body = bytes()
    from io import BytesIO
    stream = BytesIO()
    p = canvas.Canvas(stream, pagesize=letter)
    width, height = letter
    y = height - 50
    p.setTitle(str(payload.get("title", "Intelligence Report")))
    p.setFont("Helvetica-Bold", 18)
    p.drawString(50, y, str(payload.get("title", "Intelligence Report"))[:80])
    y -= 30
    p.setFont("Helvetica", 9)

    def write(text: str):
        nonlocal y
        for line in str(text).splitlines() or [""]:
            for chunk in [line[i:i+95] for i in range(0, len(line), 95)] or [""]:
                if y < 50:
                    p.showPage(); p.setFont("Helvetica", 9); y = height - 50
                p.drawString(50, y, chunk[:95]); y -= 12

    write(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    write(f"Influencer overview: {payload.get('overview', 'Not supplied')}")
    write("Seven module results:")
    for key, value in (payload.get("module_results") or {}).items():
        write(f"- {key}: {value}")
    write(f"Trust score: {payload.get('trust_score', 'Not available')}")
    write(f"AI explanation: {payload.get('explanation', 'Not supplied')}")
    write(f"Supporting evidence: {payload.get('evidence', 'Not supplied')}")
    write(f"Recommendations: {payload.get('recommendations', 'Not supplied')}")
    write(f"Data limitations: {payload.get('limitations', 'Data availability and source limitations should be documented.')}")
    p.save()
    body = stream.getvalue()
    return Response(content=body, media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=intelligence-report.pdf"})
