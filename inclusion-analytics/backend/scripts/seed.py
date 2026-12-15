"""
Seed script — provisions realistic demo tenants, users, and 1,500 synthetic employee records.

Idempotent: Safe to execute repeatedly without duplicating rows or raising errors.
Run with:
    docker-compose exec backend python scripts/seed.py
    # or locally:
    python scripts/seed.py
"""
from __future__ import annotations

import asyncio
import datetime
import os
import random
import sys
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# Ensure backend root and repository root are on sys.path
backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
for p in (backend_root, repo_root):
    if p not in sys.path:
        sys.path.insert(0, p)

from passlib.context import CryptContext
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.database import Base
import app.models  # noqa: F401
from app.models.dataset import Dataset
from app.models.employee import Employee
from app.models.role import Role
from app.models.tenant import Tenant
from app.models.user import User
from app.models.ml import GlobalImportance, ModelRegistry, Prediction

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
settings = get_settings()

DEMO_ADMIN_PASSWORD = "DemoAdmin123!"
DEMO_VIEWER_PASSWORD = "DemoViewer123!"
OTHER_ADMIN_PASSWORD = "OtherAdmin123!"


async def _seed_with_session(session: AsyncSession) -> None:
        # ── 1. Roles ──────────────────────────────────────────────────────
        roles_data = [
            (
                "admin",
                {
                    "can_upload": True,
                    "can_view_analytics": True,
                    "can_manage_users": True,
                    "can_view_shap": True,
                },
            ),
            (
                "viewer",
                {
                    "can_upload": False,
                    "can_view_analytics": True,
                    "can_manage_users": False,
                    "can_view_shap": False,
                },
            ),
        ]
        role_map: dict[str, Role] = {}
        for role_name, perms in roles_data:
            stmt = select(Role).where(Role.name == role_name)
            role = (await session.execute(stmt)).scalar_one_or_none()
            if role is None:
                role = Role(id=uuid.uuid4(), name=role_name, permissions=perms)
                session.add(role)
                await session.flush()
                print(f"[+] Created role: {role_name}")
            role_map[role_name] = role

        # ── 2. Tenants ────────────────────────────────────────────────────
        # Tenant 1: Demo University
        stmt = select(Tenant).where(Tenant.domain == "demo.com")
        demo_tenant = (await session.execute(stmt)).scalar_one_or_none()
        if demo_tenant is None:
            demo_tenant = Tenant(
                id=uuid.UUID("b1fd9fc1-b794-4469-a634-01442ce95042"),
                name="Demo University",
                domain="demo.com",
            )
            session.add(demo_tenant)
            await session.flush()
            print(f"[+] Created primary tenant: Demo University ({demo_tenant.id})")
        else:
            print(f"[*] Found existing tenant: Demo University ({demo_tenant.id})")

        # Tenant 2: Other Institute (for isolation tests)
        stmt = select(Tenant).where(Tenant.domain == "other.edu")
        other_tenant = (await session.execute(stmt)).scalar_one_or_none()
        if other_tenant is None:
            other_tenant = Tenant(
                id=uuid.UUID("b2b5369e-bf87-4043-ad31-33b1808748a5"),
                name="Other Institute",
                domain="other.edu",
            )
            session.add(other_tenant)
            await session.flush()
            print(f"[+] Created secondary tenant: Other Institute ({other_tenant.id})")
        else:
            print(f"[*] Found existing tenant: Other Institute ({other_tenant.id})")

        # ── 3. Users ──────────────────────────────────────────────────────
        users_to_seed = [
            ("admin@demo.com", DEMO_ADMIN_PASSWORD, "admin", demo_tenant.id, uuid.UUID("c2026272-3f23-491b-8414-52036e2145f4")),
            ("viewer@demo.com", DEMO_VIEWER_PASSWORD, "viewer", demo_tenant.id, uuid.UUID("11fc7d73-c5b3-4a00-aea4-369e1babffe6")),
            ("admin@other.edu", OTHER_ADMIN_PASSWORD, "admin", other_tenant.id, uuid.UUID("fc58e9fc-26fe-4297-859c-17174614f4b8")),
        ]
        for email, plain_pw, r_name, t_id, fixed_uid in users_to_seed:
            stmt = select(User).where(User.email == email)
            user = (await session.execute(stmt)).scalar_one_or_none()
            if user is None:
                user = User(
                    id=fixed_uid,
                    email=email,
                    password_hash=pwd_ctx.hash(plain_pw),
                    role_id=role_map[r_name].id,
                    tenant_id=t_id,
                    is_active=True,
                )
                session.add(user)
                await session.flush()
                print(f"[+] Created user: {email} ({r_name})")
            else:
                print(f"[*] Found existing user: {email}")

        # ── 4. Dataset & Employees for Demo University ─────────────────────
        dataset_filename = "demo_university_hr_data.csv"
        stmt = select(Dataset).where(
            Dataset.tenant_id == demo_tenant.id,
            Dataset.filename == dataset_filename,
        )
        demo_dataset = (await session.execute(stmt)).scalar_one_or_none()

        admin_user_stmt = select(User).where(User.email == "admin@demo.com")
        admin_user = (await session.execute(admin_user_stmt)).scalar_one()

        if demo_dataset is None:
            demo_dataset = Dataset(
                id=uuid.uuid4(),
                tenant_id=demo_tenant.id,
                filename=dataset_filename,
                uploaded_by=admin_user.id,
                status="completed",
                row_count=1500,
                error_report=None,
            )
            session.add(demo_dataset)
            await session.flush()
            print(f"[+] Created dataset record: {dataset_filename}")

            # Check if employees already exist
            emp_count_stmt = select(func.count()).select_from(Employee).where(
                Employee.tenant_id == demo_tenant.id
            )
            existing_count = (await session.execute(emp_count_stmt)).scalar() or 0

            if existing_count < 1500:
                print(f"[+] Generating 1,500 synthetic employee records with seeded metrics...")
                rng = random.Random(42)  # Deterministic seed for reproducible data

                departments = [
                    ("Engineering", 450),
                    ("Sales", 300),
                    ("Marketing", 250),
                    ("Human Resources", 200),
                    ("Finance", 200),
                    ("Legal & Compliance", 100),
                ]

                job_levels = ["Entry", "Associate", "Senior", "Lead", "Director", "Executive"]
                level_weights = [0.30, 0.30, 0.22, 0.10, 0.06, 0.02]

                genders = ["Female", "Male", "Non-Binary"]
                gender_weights = [0.46, 0.50, 0.04]

                ethnicities = [
                    "White",
                    "Asian",
                    "Black or African American",
                    "Hispanic or Latino",
                    "Two or More Races",
                ]
                ethnicity_weights = [0.55, 0.20, 0.12, 0.10, 0.03]

                base_salaries = {
                    "Entry": 65000,
                    "Associate": 88000,
                    "Senior": 125000,
                    "Lead": 160000,
                    "Director": 210000,
                    "Executive": 310000,
                }

                employees: list[Employee] = []
                emp_seq = 1

                for dept_name, count in departments:
                    for _ in range(count):
                        level = rng.choices(job_levels, weights=level_weights, k=1)[0]
                        gender = rng.choices(genders, weights=gender_weights, k=1)[0]
                        ethnicity = rng.choices(ethnicities, weights=ethnicity_weights, k=1)[0]

                        # Seed suppression: In Legal & Compliance, make Non-Binary exactly 3 individuals
                        if dept_name == "Legal & Compliance" and emp_seq <= 3:
                            gender = "Non-Binary"
                            ethnicity = "Two or More Races"

                        # Base tenure by level
                        level_idx = job_levels.index(level)
                        tenure = round(max(0.5, rng.gauss(level_idx * 2.2 + 1.5, 1.2)), 1)

                        # Seed pay gap: In Senior+ levels, males receive ~12% higher baseline in Engineering/Sales
                        base = base_salaries[level]
                        variance = rng.gauss(0, base * 0.08)
                        salary = base + variance

                        if gender == "Male" and level_idx >= 2 and dept_name in ("Engineering", "Sales"):
                            salary *= 1.12
                        elif gender == "Female" and level_idx >= 3:
                            salary *= 0.94

                        salary = round(max(45000.0, salary), 2)

                        # Seed promotion gap: underrepresented groups have lower promotion rates
                        promoted_prob = 0.16
                        if gender == "Female" and level_idx >= 2:
                            promoted_prob = 0.09
                        if ethnicity in ("Black or African American", "Hispanic or Latino"):
                            promoted_prob *= 0.85
                        promoted = rng.random() < promoted_prob

                        # Attrition rate
                        attrited = rng.random() < 0.11

                        # Hire date
                        days_ago = int(tenure * 365) + rng.randint(0, 30)
                        hire_d = datetime.date(2024, 1, 1) - datetime.timedelta(days=days_ago)

                        emp = Employee(
                            id=uuid.uuid4(),
                            tenant_id=demo_tenant.id,
                            dataset_id=demo_dataset.id,
                            employee_id=f"EMP{emp_seq:05d}",
                            department=dept_name,
                            gender=gender,
                            ethnicity=ethnicity,
                            tenure=tenure,
                            job_level=level,
                            salary=salary,
                            promoted_flag=promoted,
                            attrited_flag=attrited,
                            hire_date=hire_d,
                        )
                        employees.append(emp)
                        emp_seq += 1

                session.add_all(employees)
                print(f"[+] Successfully seeded {len(employees)} synthetic employees.")
        else:
            print(f"[*] Found existing demo dataset: {demo_dataset.id}")

        await session.commit()

        # Recompute core metrics (with bootstrap CIs) if missing for seeded demo dataset
        from app.models.metric import MetricRepresentation
        from app.services.metrics_service import recompute_metrics
        rep_count_stmt = select(func.count()).select_from(MetricRepresentation).where(
            MetricRepresentation.tenant_id == demo_tenant.id,
            MetricRepresentation.dataset_id == demo_dataset.id,
        )
        existing_metrics = (await session.execute(rep_count_stmt)).scalar() or 0
        if existing_metrics == 0:
            recomp_res = await recompute_metrics(
                tenant_id=demo_tenant.id,
                dataset_id=demo_dataset.id,
                db=session,
            )
            print(f"[+] Successfully computed demo metrics ({recomp_res}).")

        # Seed ModelRegistry
        stmt_reg = select(ModelRegistry).where(ModelRegistry.version == "1.0.0")
        reg_item = (await session.execute(stmt_reg)).scalar_one_or_none()
        if not reg_item:
            session.add(
                ModelRegistry(
                    id=uuid.uuid4(),
                    name="Inclusion Analytics Attrition Risk Predictor",
                    version="1.0.0",
                    metrics={"roc_auc": 0.812, "pr_auc": 0.584, "brier_score": 0.088, "f1_score": 0.562},
                    threshold={"low": "< 0.20", "medium": "0.20 - 0.45", "high": ">= 0.45"},
                    is_active=True,
                )
            )

        # Seed GlobalImportance
        stmt_imp = select(GlobalImportance).where(GlobalImportance.model_version == "1.0.0")
        imp_item = (await session.execute(stmt_imp)).scalar_one_or_none()
        if not imp_item:
            imp_items = [
                {"feature": "salary_vs_job_level_median", "label": "Salary vs Job-Level Median", "importance": 0.428, "direction_hint": "Lower relative compensation is associated with higher turnover risk."},
                {"feature": "tenure", "label": "Organizational Tenure", "importance": 0.264, "direction_hint": "Early tenure (< 1.5 yrs) correlates with elevated attrition risk."},
                {"feature": "department", "label": "Department Placement", "importance": 0.187, "direction_hint": "Turnover rates vary across faculties."},
                {"feature": "promoted_flag", "label": "Recent Promotion Status", "importance": 0.142, "direction_hint": "Absence of recent promotion correlates with higher turnover."},
                {"feature": "job_level", "label": "Job Level / Seniority", "importance": 0.098, "direction_hint": "Entry-level staffing cohorts exhibit higher turnover velocity."},
            ]
            session.add(GlobalImportance(id=uuid.uuid4(), model_version="1.0.0", items=imp_items))

        await session.commit()

        # Batch ML predictions for demo dataset
        from app.services.ml_service import run_batch_predictions
        pred_res = await run_batch_predictions(
            tenant_id=demo_tenant.id,
            dataset_id=demo_dataset.id,
            model_version="1.0.0",
            db=session,
        )
        print(f"[+] Successfully seeded {pred_res['predictions_count']} ML predictions & explanations.")

        # Seed Alert Thresholds and Evaluate Initial Alerts
        from app.services.alert_service import ensure_default_thresholds, generate_alerts
        await ensure_default_thresholds(demo_tenant.id, session)
        await ensure_default_thresholds(other_tenant.id, session)
        alert_res = await generate_alerts(
            tenant_id=demo_tenant.id,
            dataset_id=demo_dataset.id,
            db=session,
        )
        await session.commit()
        print(f"[+] Successfully evaluated alerts: {alert_res['alerts_created']} created, {alert_res['suppressed_groups_count']} suppressed.")


async def seed(session: Optional[AsyncSession] = None) -> None:
    print("=" * 70)
    print("Starting Inclusion Analytics Platform database seed...")
    print("=" * 70)

    if session is not None:
        await _seed_with_session(session)
        return

    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as sess:
        await _seed_with_session(sess)

    await engine.dispose()

    print("\n" + "=" * 70)
    print("Database seeding completed successfully! Demo Credentials:")
    print("=" * 70)
    print("1. Demo University (Primary Tenant)")
    print(f"   - Admin:  admin@demo.com  | Password: {DEMO_ADMIN_PASSWORD}")
    print(f"   - Viewer: viewer@demo.com | Password: {DEMO_VIEWER_PASSWORD}")
    print("\n2. Other Institute (Tenant Isolation)")
    print(f"   - Admin:  admin@other.edu | Password: {OTHER_ADMIN_PASSWORD}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(seed())

