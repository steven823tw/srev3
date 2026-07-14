"""Test imports to find the issue."""
import sys
sys.path.insert(0, ".")

print("1. Testing basic imports...")
try:
    from app.config import get_settings
    print("  OK: config")
except Exception as e:
    print(f"  FAIL: config - {e}")

print("2. Testing database...")
try:
    from app.core.database import _get_engine
    print("  OK: database")
except Exception as e:
    print(f"  FAIL: database - {e}")

print("3. Testing models...")
try:
    from app.models import Base
    print("  OK: models")
except Exception as e:
    print(f"  FAIL: models - {e}")

print("4. Testing HST checks...")
try:
    from app.hst_checks import auto_discover, list_checks
    auto_discover()
    checks = list_checks()
    print(f"  OK: {len(checks)} checks loaded")
except Exception as e:
    print(f"  FAIL: hst_checks - {e}")

print("5. Testing HST engine...")
try:
    from app.services.hst_engine import get_hst_engine
    engine = get_hst_engine()
    print(f"  OK: engine created")
except Exception as e:
    print(f"  FAIL: hst_engine - {e}")

print("6. Testing inspection scheduler...")
try:
    from app.services.inspection_scheduler import InspectionSchedule
    print(f"  OK: scheduler model imported")
except Exception as e:
    print(f"  FAIL: scheduler - {e}")

print("7. Testing router...")
try:
    from app.api.router import api_router
    print(f"  OK: router imported")
except Exception as e:
    print(f"  FAIL: router - {e}")

print("8. Testing full app creation...")
try:
    from app.main import create_app
    app = create_app()
    print(f"  OK: app created")
except Exception as e:
    print(f"  FAIL: app creation - {e}")

print("\nDone.")
