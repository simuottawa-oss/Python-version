"""Source launcher and PyInstaller entry point."""

import os
import sys


def _run_physics_check(log_path):
    """Capture tracebacks even when the packaged app has no console."""
    from contextlib import redirect_stderr, redirect_stdout
    import faulthandler
    import traceback

    with open(log_path, "w", encoding="utf-8", buffering=1) as log:
        with redirect_stdout(log), redirect_stderr(log):
            faulthandler.dump_traceback_later(40, file=log)
            try:
                print("Starting packaged physics check")
                from simuo.app import main

                return main()
            except Exception:
                traceback.print_exc()
                return 1
            finally:
                faulthandler.cancel_dump_traceback_later()


if __name__ == "__main__":
    log_path = os.environ.get("SIMUO_PHYSICS_CHECK_LOG")
    if log_path and sys.argv[1:] == ["--check-physics"]:
        sys.exit(_run_physics_check(log_path))
    from simuo.app import main

    sys.exit(main())
