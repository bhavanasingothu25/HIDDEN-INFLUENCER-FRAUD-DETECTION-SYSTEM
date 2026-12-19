from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any, Iterable

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix, roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity


def _number(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _risk(score: float) -> str:
    if score >= 67:
        return "High"
    if score >= 34:
        return "Medium"
    return "Low"


def fake_followers(payload: dict[str, Any]) -> dict[str, Any]:
    followers = payload.get("followers") or []
    activity = payload.get("activity") or []
    growth = payload.get("growth") or []
    engagement = payload.get("engagement") or payload.get("engagement_quality")
    if not followers and not activity and not growth and engagement is None:
        return {"status": "insufficient_data", "classification": "Insufficient Data", "confidence": 0,
                "estimated_suspicious_percentage": None, "quality_indicators": [], "evidence": [],
                "disclaimer": "No authorized analytics supplied; missing fields were not treated as fraud."}

    df = pd.DataFrame(followers if isinstance(followers, list) else [])
    indicators: list[str] = []
    scores: list[float] = []
    if activity:
        active = sum(bool(x) for x in activity)
        inactive_ratio = 1 - active / len(activity)
        scores.append(inactive_ratio * 100)
        if inactive_ratio >= .35:
            indicators.append("High inactive or unavailable activity ratio")
    if growth:
        values = [_number(x) for x in growth]
        values = [x for x in values if x is not None]
        if len(values) >= 3:
            med = float(np.median(values))
            spikes = sum(v > med * 2.5 for v in values)
            if spikes:
                scores.append(min(100, spikes / len(values) * 100))
                indicators.append("Unusual growth spikes detected")
    if engagement is not None:
        eng = _number(engagement)
        if eng is not None:
            scores.append(max(0, min(100, (100-eng)*.7)))
            if eng < 25:
                indicators.append("Low engagement quality")
    if not df.empty:
        for col in ("username_length", "profile_completeness"):
            if col in df:
                vals = pd.to_numeric(df[col], errors="coerce").dropna()
                if not vals.empty:
                    if col == "profile_completeness" and vals.mean() < 35:
                        scores.append(65); indicators.append("Repetitive or incomplete profile characteristics")
    score = float(np.mean(scores)) if scores else 0
    estimated = round(min(100, score), 1)
    return {"status": "prediction", "classification": _risk(score), "confidence": round(min(.95, .35 + len(scores)*.12), 2),
            "estimated_suspicious_percentage": estimated, "quality_indicators": indicators or ["No strong indicator in supplied fields"],
            "evidence": [{"signal": "computed_risk_index", "value": estimated}, {"signal": "fields_analyzed", "value": len(scores)}],
            "disclaimer": "Prediction based only on authorized supplied analytics; it is not a verified account fact."}


POSITIVE = {"good", "love", "great", "excellent", "amazing", "helpful", "thanks", "best"}
NEGATIVE = {"bad", "hate", "poor", "worst", "spam", "fake", "terrible", "awful"}


def audience_interests(payload: dict[str, Any]) -> dict[str, Any]:
    comments = [str(x) for x in (payload.get("comments") or []) if str(x).strip()]
    content_topics = [str(x) for x in (payload.get("content_topics") or []) if str(x).strip()]
    if not comments:
        return {"status": "insufficient_data", "audience_interest_categories": [], "content_relevance_score": None,
                "sentiment": {}, "topic_engagement": [], "disclaimer": "No comment text supplied."}
    words = re.findall(r"[a-zA-Z][a-zA-z]+", " ".join(comments).lower())
    stop = set("the a an and or but is are was were be been being to of for from in on with at it this that as by".split())
    topics = Counter(w for w in words if w not in stop and len(w) > 3)
    sentiment_words = [w for w in words]
    pos = sum(w in POSITIVE for w in sentiment_words)
    neg = sum(w in NEGATIVE for w in sentiment_words)
    neutral = max(0, len(sentiment_words)-pos-neg)
    relevance = None
    if content_topics:
        corpus = comments + content_topics
        matrix = TfidfVectorizer(stop_words="english").fit_transform(corpus)
        scores = cosine_similarity(matrix[:len(comments)], matrix[len(comments):]).mean()
        relevance = round(float(scores)*100, 1)
    return {"status": "analysis", "audience_interest_categories": [k for k,_ in topics.most_common(5)],
            "content_relevance_score": relevance, "sentiment": {"positive": pos, "negative": neg, "neutral": neutral},
            "topic_engagement": [{"topic": k, "mentions": v} for k,v in topics.most_common(8)],
            "method": "Lexicon sentiment and TF-IDF semantic similarity; no large pretrained model claimed",
            "disclaimer": "Analysis of supplied authorized text only."}


def location(payload: dict[str, Any]) -> dict[str, Any]:
    distribution = payload.get("audience_distribution") or {}
    claimed = payload.get("claimed_locations") or payload.get("claimed_location")
    reported = payload.get("reported_locations") or payload.get("reported_location") or {}
    target = payload.get("target_locations") or payload.get("campaign_target_locations") or []
    if not distribution and not reported:
        return {"status": "insufficient_data", "geographic_distribution": {}, "consistency_indicators": [],
                "target_audience_match": None, "alerts": [], "disclaimer": "No authorized geographic analytics supplied."}
    dist = {str(k): _number(v) or 0 for k,v in distribution.items()}
    reported_set = set(reported if isinstance(reported, list) else reported.keys())
    claimed_set = set(claimed if isinstance(claimed, list) else ([claimed] if claimed else []))
    inconsistencies = sorted(reported_set.symmetric_difference(claimed_set)) if claimed_set or reported_set else []
    target_set = set(target if isinstance(target,list) else [target])
    match = None
    if target_set:
        overlap = target_set.intersection(dist)
        match = round(sum(dist[k] for k in overlap)/max(1,sum(dist.values()))*100,1)
    alerts = ["Reported and claimed location sets differ"] if inconsistencies else []
    if target_set and (match or 0) < 25:
        alerts.append("Low match to campaign target locations")
    return {"status":"analysis","geographic_distribution":dist,"consistency_indicators":["Location sets differ" if inconsistencies else "No difference supplied"],
            "target_audience_match":match,"location_inconsistencies":inconsistencies,"alerts":alerts,
            "disclaimer":"Geographic analytics require validation against the authorized source."}


def campaign(payload: dict[str, Any]) -> dict[str, Any]:
    promised = payload.get("promised_deliverables") or payload.get("requirements") or []
    delivered = payload.get("delivered_deliverables") or payload.get("deliveries") or []
    deadline = payload.get("deadline")
    now = payload.get("as_of")
    performance = payload.get("performance") or {}
    if not promised and not delivered and not performance:
        return {"status":"insufficient_data","compliance_score":None,"delivery_report":[],"performance_alerts":[],
                "disclaimer":"No campaign requirements or delivery/performance data supplied."}
    promised_set={str(x).lower() for x in promised}; delivered_set={str(x).lower() for x in delivered}
    delivery = [{"item":x,"delivered":x.lower() in delivered_set} for x in promised]
    completeness=(len(delivered_set.intersection(promised_set))/len(promised_set)*100) if promised_set else None
    deadline_alert=[]
    if deadline:
        try:
            due=datetime.fromisoformat(str(deadline).replace("Z","+00:00"))
            ref=datetime.fromisoformat(str(now).replace("Z","+00:00")) if now else datetime.now(due.tzinfo)
            if ref>due and completeness is not None and completeness<100: deadline_alert=["Deadline passed with incomplete promised deliverables"]
        except ValueError: deadline_alert=["Deadline format could not be validated"]
    alerts=list(deadline_alert)
    actual=_number(performance.get("actual")); expected=_number(performance.get("expected"))
    if actual is not None and expected is not None and expected>0:
        variance=(actual-expected)/expected*100
        if abs(variance)>=50: alerts.append(f"Performance differs by {variance:.1f}%")
    score=round(completeness or 0,1)
    return {"status":"analysis","compliance_score":score,"delivery_report":delivery,"performance_alerts":alerts,
            "disclaimer":"Compliance result is based on supplied campaign records, not independent platform verification."}


def conversations(payload: dict[str, Any]) -> dict[str, Any]:
    comments=[str(x).strip() for x in (payload.get("comments") or []) if str(x).strip()]
    if len(comments)<2:
        return {"status":"insufficient_data","authenticity_indicators":[],"repeated_comments":[],"alerts":[],"diversity":None,
                "disclaimer":"At least two supplied comments are needed for similarity analysis."}
    vectorizer=TfidfVectorizer(stop_words="english")
    matrix=vectorizer.fit_transform(comments)
    sim=cosine_similarity(matrix)
    pairs=[]
    for i in range(len(comments)):
        for j in range(i+1,len(comments)):
            if sim[i,j]>=.85: pairs.append({"comment_1":i,"comment_2":j,"similarity":round(float(sim[i,j]),3)})
    unique=len(set(comments))
    diversity=round(unique/len(comments)*100,1)
    counts=Counter(comments)
    repeated=[{"comment":c,"count":n} for c,n in counts.items() if n>1]
    alerts=[] 
    if pairs: alerts.append("High semantic/text similarity among comments")
    if diversity<50: alerts.append("Low conversation diversity")
    return {"status":"analysis","authenticity_indicators":["Repeated/similar comments present" if pairs or repeated else "No strong repeated-pattern indicator"],
            "repeated_comments":repeated,"similar_pairs":pairs,"suspicious_conversation_alerts":alerts,"conversation_diversity":diversity,
            "disclaimer":"Pattern prediction only; coordination cannot be concluded from similarity alone."}


PROMO_TERMS={"ad","sponsored","promo","promotion","paid","affiliate","discount","collab","partner","giveaway"}
DISCLOSURE_TERMS={"ad","sponsored","paid partnership","gifted","affiliate","use code"}


def promotions(payload: dict[str, Any]) -> dict[str, Any]:
    text=" ".join(str(x) for x in (payload.get("text") or payload.get("caption") or [])).lower()
    image_text=" ".join(str(x) for x in (payload.get("image_text") or [])).lower()
    combined=f"{text} {image_text}"
    brand_mentions=[str(x) for x in (payload.get("brands") or []) if str(x).lower() in combined]
    hashtags=re.findall(r"#([a-z0-9_]+)", combined)
    promo_hits=sorted(PROMO_TERMS.intersection(set(re.findall(r"[a-z]+", combined))))
    disclosure_hits=sorted(DISCLOSURE_TERMS.intersection(set(re.findall(r"[a-z ]+", combined))))
    disclosure_label=bool(payload.get("paid_partnership_label"))
    has_disclosure=bool(disclosure_hits or disclosure_label)
    if not combined.strip() and not disclosure_label:
        return {"status":"insufficient_data","classification":"Insufficient Data","disclosure_status":"Unknown",
                "missing_disclosure_alerts":[],"evidence":[],"disclaimer":"No caption, OCR text or platform label supplied."}
    promotional=bool(promo_hits or brand_mentions or any(h in PROMO_TERMS for h in hashtags))
    return {"status":"analysis","classification":"Promotional" if promotional else "Not identified as promotional",
            "disclosure_status":"Disclosure identified" if has_disclosure else ("Potential missing disclosure" if promotional else "No promotional signal"),
            "missing_disclosure_alerts":["Potentially missing disclosure"] if promotional and not has_disclosure else [],
            "evidence":{"promotional_terms":promo_hits,"brand_mentions":brand_mentions,"hashtags":hashtags,"disclosure_terms":disclosure_hits},
            "disclaimer":"Language detection is not legal or platform-policy verification."}


def account_classification(payload: dict[str, Any]) -> dict[str, Any]:
    fields={k:_number(payload.get(k)) for k in ("posting_consistency","profile_completeness","follower_following_ratio","engagement_rate","account_age_days","activity_rate")}
    supplied={k:v for k,v in fields.items() if v is not None}
    if len(supplied)<2:
        return {"status":"insufficient_data","classification":"Insufficient Data","confidence":0,"risk":"Low",
                "evidence":[],"disclaimer":"Fewer than two account features supplied; missing fields were not scored as fraud."}
    risk=0
    evidence=[]
    if "posting_consistency" in supplied and supplied["posting_consistency"]>95: risk+=25;evidence.append("Highly uniform posting pattern")
    if "profile_completeness" in supplied and supplied["profile_completeness"]<30: risk+=20;evidence.append("Sparse profile")
    if "follower_following_ratio" in supplied and supplied["follower_following_ratio"]<.05: risk+=15;evidence.append("Very low follower/following ratio")
    if "engagement_rate" in supplied and supplied["engagement_rate"]<1: risk+=15;evidence.append("Very low engagement")
    if "account_age_days" in supplied and supplied["account_age_days"]<30: risk+=10;evidence.append("Very new account")
    classification="Likely Automated" if risk>=55 else ("Suspicious" if risk>=35 else "Likely Genuine")
    confidence=round(min(.9,.25+len(supplied)*.08+risk/500),2)
    return {"status":"prediction","classification":classification,"confidence":confidence,"risk":_risk(risk),
            "evidence":evidence,"disclaimer":"Heuristic classification based on supplied features; not a verified automated or genuine identity."}


def aggregate(module_results: dict[str, Any]) -> dict[str, Any]:
    risk_scores={"Low":15,"Medium":50,"High":85}
    values=[]
    weights={"fake_followers":.22,"audience":.08,"location":.12,"campaign":.18,"conversations":.15,"promotions":.15,"account":.10}
    evidence=[]
    for key,result in module_results.items():
        risk=result.get("risk") or result.get("classification")
        value=risk_scores.get(risk)
        if value is not None:
            values.append((weights.get(key, .1),value))
            evidence.append({"module":key,"risk":risk})
    fraud_score=round(sum(w*v for w,v in values)/sum(w for w,v in values),1) if values else None
    trust=None if fraud_score is None else round(max(0,100-fraud_score),1)
    return {"multi_signal_risk_score":fraud_score,"risk_classification":_risk(fraud_score) if fraud_score is not None else "Insufficient",
            "influencer_trust_score":trust,"supporting_evidence":evidence,
            "disclaimer":"Aggregated prediction; unavailable modules contribute no fraud evidence."}


def evaluate(y_true: Iterable[int], y_pred: Iterable[int], y_score: Iterable[float] | None = None) -> dict[str, Any]:
    yt=list(y_true); yp=list(y_pred)
    if not yt or len(yt)!=len(yp): return {"status":"insufficient_data","disclaimer":"Labels and predictions must be non-empty and equal length."}
    precision,recall,f1,_=precision_recall_fscore_support(yt,yp,average="binary",zero_division=0)
    metrics={"accuracy":round(float(accuracy_score(yt,yp)),4),"precision":round(float(precision),4),
             "recall":round(float(recall),4),"f1":round(float(f1),4),"confusion_matrix":confusion_matrix(yt,yp).tolist(),
             "false_positive_rate":None,"roc_auc":None}
    cm=confusion_matrix(yt,yp,labels=[0,1])
    fp=int(cm[0,1]); tn=int(cm[0,0]); metrics["false_positive_rate"]=round(fp/(fp+tn),4) if fp+tn else None
    if y_score is not None:
        try: metrics["roc_auc"]=round(float(roc_auc_score(yt,list(y_score))),4)
        except ValueError: pass
    return {"status":"evaluation","metrics":metrics,"disclaimer":"Metrics describe the supplied labelled dataset, not real-world deployed performance."}


def explain(payload: dict[str, Any]) -> dict[str, Any]:
    rows = payload.get("features") or []
    labels = payload.get("labels") or []
    if len(rows) < 4 or len(rows) != len(labels):
        return {"status":"insufficient_data","explanation":[],
                "disclaimer":"SHAP explanation requires at least four labelled feature rows; no result is inferred."}
    frame = pd.DataFrame(rows).apply(pd.to_numeric, errors="coerce").fillna(0)
    try:
        from sklearn.linear_model import LogisticRegression
        model = LogisticRegression(max_iter=500).fit(frame, labels)
        instance = pd.DataFrame([payload.get("instance") or rows[-1]])[frame.columns].apply(pd.to_numeric, errors="coerce").fillna(0)
        import shap
        explainer = shap.Explainer(model, frame)
        values = explainer(instance)
        raw = np.asarray(values.values)
        vector = raw[0, :, 1] if raw.ndim == 3 else raw[0]
        explanation=[{"feature":str(name),"shap_value":round(float(value),5)}
                     for name,value in zip(frame.columns, vector)]
        explanation.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
        return {"status":"explanation","method":"SHAP Explainer on a labelled logistic baseline",
                "explanation":explanation,"disclaimer":"SHAP explains this training baseline, not independently verified social-media fraud."}
    except Exception as error:
        return {"status":"unavailable","explanation":[],"error":type(error).__name__,
                "disclaimer":"SHAP computation could not run in this environment; no fraud explanation was inferred."}
