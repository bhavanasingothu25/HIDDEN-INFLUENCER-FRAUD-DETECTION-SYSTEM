from phase3 import compare, recommend, campaign_analytics, pdf_report
from phase3 import ComparisonRequest, RecommendationRequest, CampaignRequest, Influencer


def test_comparison_missing_values_not_penalized():
    result = compare(ComparisonRequest(influencers=[
        Influencer(name="A", trust_score=80),
        Influencer(name="B", trust_score=60, audience_quality=90),
    ]))
    assert result["status"] == "comparison"
    assert result["rows"][0]["dimensions"]["audience_quality"] is None


def test_recommendation():
    result = recommend(RecommendationRequest(
        interests=["fitness"],
        locations=["US"],
        influencers=[Influencer(name="A", trust_score=80, interest_relevance=70, geographic_consistency=60)],
    ))
    assert result["recommendations"][0]["name"] == "A"


def test_campaign_analytics():
    result = campaign_analytics(CampaignRequest(
        requirements=["post", "story"], deliverables=[{"name": "post", "delivered": True}],
    ))
    assert result["compliance_score"] == 50


def test_pdf_generation():
    response = pdf_report({"title": "Test", "overview": "Authorized test data"})
    assert response.media_type == "application/pdf"
    assert response.body.startswith(b"%PDF")
