from fastapi import APIRouter

from . import services

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/fake-followers")
def fake_followers(payload: dict):
    return services.fake_followers(payload)


@router.post("/audience-interests")
def audience_interests(payload: dict):
    return services.audience_interests(payload)


@router.post("/locations")
def locations(payload: dict):
    return services.location(payload)


@router.post("/campaigns")
def campaigns(payload: dict):
    return services.campaign(payload)


@router.post("/conversations")
def conversations(payload: dict):
    return services.conversations(payload)


@router.post("/promotions")
def promotions(payload: dict):
    return services.promotions(payload)


@router.post("/account-classification")
def account_classification(payload: dict):
    return services.account_classification(payload)


@router.post("/multi-signal")
def multi_signal(payload: dict):
    return services.aggregate(payload)


@router.post("/evaluation")
def evaluation(payload: dict):
    return services.evaluate(payload.get("y_true", []), payload.get("y_pred", []), payload.get("y_score"))


@router.post("/explain")
def explain(payload: dict):
    return services.explain(payload)
