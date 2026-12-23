"""Reads today's app sessions from Android's usage events."""
import datetime as dt

from kivy.utils import platform


def merge(events, now, skip=(), gap=60000, shortest=60000):
    """events: (package, is_open, ms). Returns [package, start, end] sessions."""
    opened, raw = {}, []
    for pkg, is_open, ms in events:
        if is_open:
            opened.setdefault(pkg, ms)
        elif pkg in opened:
            raw.append([pkg, opened.pop(pkg), ms])
    raw += [[pkg, start, now] for pkg, start in opened.items()]
    out = []
    for pkg, start, end in sorted(raw, key=lambda s: s[1]):
        if pkg in skip:
            continue
        if out and out[-1][0] == pkg and start - out[-1][2] <= gap:
            out[-1][2] = max(out[-1][2], end)
        else:
            out.append([pkg, start, end])
    return [s for s in out if s[2] - s[1] >= shortest]
    
    
def activity():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity
    
    
def open_settings():
    if platform != "android":
        return 
    from jnius import autoclass
    Intent = autoclass("android.content.Intent")
    activity().startActivity(Intent("android.settings.USAGE_ACCESS_SETTINGS"))
    

def today():
    """Returns [(app name, package, start_ms, end_ms)], or None without access."""
    if platform != "android":
        return None
    from jnius import autoclass
    act = activity()
    midnight = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    now = int(dt.datetime.now().timestamp() * 1000)
    events = act.getSystemService("usagestats").queryEvents(int(midnight * 1000), now)
    event = autoclass("android.app.usage.UsageEvents$Event")()
    found = []
    while events.hasNextEvent():
        events.getNextEvent(event)
        kind = event.getEventType()
        if kind in (1, 2):  # opened, closed
            found.append((event.getPackageName(), kind == 1, event.getTimeStamp()))
    if not found:
        return None
    pm = act.getPackageManager()
    Intent = autoclass("android.content.Intent")
    home = Intent("android.intent.action.MAIN")
    home.addCategory("android.intent.category.HOME")
    launcher = pm.resolveActivity(home, 0)
    skip = {act.getPackageName(), "com.android.systemui"}
    if launcher:
        skip.add(launcher.activityInfo.packageName)
        
    def name(pkg):
        try:
            return str(pm.getApplicationLabel(pm.getApplicationInfo(pkg, 0)))
        except Exception:
            return pkg
            
    return [(name(p), p, s, e) for p, s, e in merge(found, now, skip)]
    
    
    
