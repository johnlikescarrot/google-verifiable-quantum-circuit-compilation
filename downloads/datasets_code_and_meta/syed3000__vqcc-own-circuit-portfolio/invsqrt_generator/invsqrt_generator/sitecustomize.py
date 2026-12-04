"""Apply the archived Linux memory budget to resident bytes on macOS."""
import os
# Darwin reserves a large virtual-address arena for Python and native modules.
# The archived Linux scripts' virtual-memory limits translate to resident limits.
import sys
if os.environ.get('SYED_SOURCE_ROOT') and sys.platform == 'darwin':
    import resource
    import threading
    import time
    old_setrlimit = resource.setrlimit
    rss_limit = 3 << 30
    def watch_rss():
        while True:
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss > rss_limit:
                os.write(2, b'Fusion source resident-memory budget exceeded\n')
                os._exit(75)
            time.sleep(0.4)
    threading.Thread(target=watch_rss, daemon=True).start()
    def resident_limit(kind, limits):
        global rss_limit
        if kind == resource.RLIMIT_AS:
            rss_limit = min([3 << 30] + [v for v in limits if 0 < v < resource.RLIM_INFINITY])
            return
        return old_setrlimit(kind, limits)
    resource.setrlimit = resident_limit
