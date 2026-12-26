"""Scanner engine public facade.

The security scanning engine lives in `app.security_checks` and is kept
independent from the API and frontend. `app.scanner` re-exports the stable
entry points so future workers/services can depend on this package only.
"""

from app.scanner.engine import ScanError, run_scan

__all__ = ["ScanError", "run_scan"]
