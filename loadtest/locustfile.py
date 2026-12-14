"""
Locust Load and Stress Testing Suite for Inclusion Analytics Platform.

Scenarios:
- Login burst authentication
- Dashboard summary under 50, 100, 200 concurrent users
- Drill-down demographic filters (gender, ethnicity, departmental breakdowns)
- Machine Learning explainability and scoring endpoints
- Large dataset upload simulation
"""
import io
import json
import random
from locust import HttpUser, between, task, tag


class InclusionAnalyticsUser(HttpUser):
    wait_time = between(0.1, 1.0)
    token = None
    headers = {}

    def on_start(self):
        """Simulate user login and token acquisition."""
        login_payload = {
            "email": "admin@example.com",
            "password": "changeme123456",
        }
        with self.client.post("/auth/login", json=login_payload, catch_response=True) as resp:
            if resp.status_code == 200:
                data = resp.json()
                self.token = data.get("access_token")
                self.headers = {
                    "Authorization": f"Bearer {self.token}",
                    "X-Request-ID": f"load_{random.randint(100000, 999999)}",
                }
                resp.success()
            else:
                resp.failure(f"Failed to authenticate: {resp.status_code}")

    @task(5)
    @tag("summary")
    def get_dashboard_summary(self):
        """Dashboard executive KPI summary (target < 300ms uncached, < 50ms cached)."""
        self.client.get("/metrics/summary", headers=self.headers, name="/metrics/summary")

    @task(3)
    @tag("drilldown")
    def get_drilldown_heatmap(self):
        """Department x Group disparity heatmap (target p95 < 800ms)."""
        params = {
            "metric": random.choice(["attrition", "promotion-gap", "representation"]),
            "dimension": random.choice(["gender", "ethnicity"]),
        }
        self.client.get("/metrics/heatmap", params=params, headers=self.headers, name="/metrics/heatmap")

    @task(3)
    @tag("drilldown")
    def get_drilldown_trend(self):
        """Historical metric trend across snapshots."""
        params = {
            "metric": random.choice(["attrition", "promotion-gap", "pay-gap", "representation"]),
            "dimension": random.choice(["gender", "ethnicity"]),
        }
        self.client.get("/metrics/trend", params=params, headers=self.headers, name="/metrics/trend")

    @task(2)
    @tag("ml")
    def get_ml_risk_summary(self):
        """Departmental risk band aggregations with small-cell suppression."""
        self.client.get("/ml/risk-summary", headers=self.headers, name="/ml/risk-summary")

    @task(2)
    @tag("ml")
    def get_global_importance(self):
        """Population-level SHAP feature importance summary."""
        self.client.get("/ml/importance/global", headers=self.headers, name="/ml/importance/global")

    @task(1)
    @tag("alerts")
    def get_alerts_summary(self):
        """Navigation badge alert counts."""
        self.client.get("/alerts/summary", headers=self.headers, name="/alerts/summary")

