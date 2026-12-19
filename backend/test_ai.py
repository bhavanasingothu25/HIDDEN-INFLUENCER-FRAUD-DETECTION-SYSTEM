from ai import services


def test_fake_followers_insufficient():
    result = services.fake_followers({})
    assert result["status"] == "insufficient_data"
    assert result["estimated_suspicious_percentage"] is None


def test_audience_insufficient():
    result = services.audience_interests({})
    assert result["status"] == "insufficient_data"


def test_location_insufficient():
    assert services.location({})["status"] == "insufficient_data"


def test_campaign_delivery():
    result = services.campaign({
        "promised_deliverables": ["post", "story"],
        "delivered_deliverables": ["post"],
        "performance": {"actual": 80, "expected": 100}
    })
    assert result["compliance_score"] == 50


def test_conversations_insufficient():
    assert services.conversations({"comments": ["only"]})["status"] == "insufficient_data"


def test_promotions_insufficient():
    assert services.promotions({})["status"] == "insufficient_data"


def test_account_insufficient():
    assert services.account_classification({"account_age_days": 100})["classification"] == "Insufficient Data"


def test_evaluation_metrics():
    result = services.evaluate([0, 0, 1, 1], [0, 1, 1, 1], [0.1, 0.6, 0.8, 0.9])
    assert result["metrics"]["accuracy"] == 0.75
    assert result["metrics"]["confusion_matrix"] == [[1, 1], [0, 2]]


def test_explain_insufficient():
    assert services.explain({"features": [{"x": 1}], "labels": [0]})["status"] == "insufficient_data"
