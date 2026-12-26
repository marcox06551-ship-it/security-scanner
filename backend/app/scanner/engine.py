"""Scanner engine facade.

Thin re-export of the existing, preserved scanning engine
(`app.services.scanner_service` + `app.security_checks`). The engine accepts a
validated URL and returns a `ScanResponse`; it has no dependency on FastAPI
routers, database models or frontend code.
"""

from app.services.scanner_service import ScanError, run_scan

__all__ = ["ScanError", "run_scan"]
