import datetime as dt
import json
import os

from kivy.app import App
from kivy.core.window import Window 
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label 
from kivy.uix.popup import Popup 
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

import usage

AMBER = (1, .72, .2, 1)
GREY = (.14, .14, .15, 1)
VERDICTS = ["Useful", "Break", "Drifted"]


def clock(ms):
    return dt.datetime.fromtimestamp(ms / 1000).strftime("%I:%M %p").lstrip("0")
    
    
def length(secs):
    hours, minutes = divmod(int(secs // 60), 60)
    return f"{hours} h {minutes} min" if hours else f"{minutes} min"
    
    
def button(text, action, colour=GREY, height=48):
    b = Button(text=text, background_normal="", background_color=colour,
               color=(0, 0, 0, 1) if colour == AMBER else (1, 1, 1, 1),
               size_hint_y=None, height=dp(height), halign="left", valign="middle",
               padding=(dp(12), dp(8)))
    b.bind(size=lambda w, s: setattr(w, "text_size", s),
           on_release=lambda *_: action())
    return b
    
    
def field(hint):
    return TextInput(hint_text=hint, multiline=False, size_hint_y=None, height=dp(48),
                     font_size=sp(17), background_color=GREY,
                     foreground_color=(1, 1, 1, 1), cursor_color=AMBER)
                     
                     
class PhoneWhyApp(App):
    def build(self):
        Window.clearcolor = (0, 0, 0, 1)
        Window.softinput_mode = "below_target"
        self.path = os.path.join(self.user_data_dir, "log.json")
        try:
            with open(self.path, encoding="utf-8") as f:
                self.data = json.load(f)
        except (OSError, ValueError):
            self.data = {"reasons": [], "tags": {}}
        self.view, self.sessions = "Today", []
        
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        self.entry = field("Why are you on your phone?")
        root.add_widget(self.entry)
        root.add_widget(button("Save reason", self.save_reason, AMBER))
        tabs = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4))
        for name in ("Today", "Log", "Summary"):
            tabs.add_widget(button(name, lambda n=name: self.show(n), height=44))
        root.add_widget(tabs)
        self.rows = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        self.rows.bind(minimum_height=self.rows.setter("height"))
        scroll = ScrollView()
        scroll.add_widget(self.rows)
        root.add_widget(scroll)
        self.refresh()
        return root 
        
    def on_pause(self):
        return True
        
    def on_resume(self):
        self.refresh()
        
    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f)
            
    def save_reason(self):
        text = self.entry.text.strip()
        if text:
            self.data["reasons"].append([int(dt.datetime.now().timestamp() * 1000), text])
            self.entry.text = ""
            self.save()
            self.show("Log")
            
    def refresh(self):
        self.sessions = usage.today()
        for _, pkg, start, end in self.sessions or []:
            tag = self.data["tags"].get(f"{pkg}|{start}")
            if tag:
                tag["secs"] = (end - start) / 1000
        self.show(self.view)
        
    def note(self, text):
        label = Label(text=text, size_hint_y=None, halign="left", color=(.8, .8, .8, 1))
        label.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                   texture_size=lambda w, v: setattr(w, "height", v[1] + dp(12)))
        self.rows.add_widget(label)
        
    def said(self, start, end):
        """Reason typed up to 10 minutes before this session began."""
        previous = max((s[3] for s in self.sessions if s[3] <= start), default=0)
        for when, text in reversed(self.data["reasons"]):
            if max(previous, start - 600000) <= when <= start + 60000:
                return text 
        return None
        
    def show(self, view):
        self.view = view
        self.rows.clear_widgets()
        if view == "Today":
            self.show_today()
        elif view == "Log":
            for when, text in reversed(self.data["reasons"][-200:]):
                day = dt.datetime.fromtimestamp(when / 1000).strftime("%d %b")
                self.note(f"{day}, {clock(when)}\n{text}")
            if not self.data["reasons"]:
                self.note("Type a reason above to start your log.")
        else:
            self.show_summary()
            
    def show_today(self):
        if self.sessions is None:
            self.note("To see screen time, turn on usage access for Phone Why, "
                      "then come back.")
            self.rows.add_widget(button("Open usage access", usage.open_settings, AMBER))
            return 
        if not self.sessions:
            self.note("No app sessions of a minute or more yet today.")
        for app, pkg, start, end in reversed(self.sessions):
            key = f"{pkg}|{start}"
            tag = self.data["tags"].get(key)
            lines = [f"{app}  {length((end - start) / 1000)}, {clock(start)}"]
            reason = self.said(start, end)
            if reason:
                lines.append(f"You said: {reason}")
            lines.append(f"{tag['verdict']}: {tag['note']}" if tag
                         else "Tap to say what it was for")
            self.rows.add_widget(button(
                "\n".join(lines), lambda a=app, k=key, s=(end - start) / 1000:
                self.ask(a, k, s), height=84))
                
    def ask(self, app, key, secs):
        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        text = field("What did you use it for?")
        text.text = self.data["tags"].get(key, {}).get("note", "")
        box.add_widget(text)
        popup = Popup(title=f"{app}, {length(secs)}", content=box,
                      size_hint=(.92, None), height=dp(340), pos_hint={"top": .95})
                    
        def pick(verdict):
            self.data["tags"][key] = {"app": app, "secs": secs, "verdict": verdict,
                                      "note": text.text.strip()}
            self.save()
            popup.dismiss()
            self.show("Today")
            
        for verdict in VERDICTS:
            box.add_widget(button(verdict, lambda v=verdict: pick(v)))
        popup.open()
        
    def show_summary(self):
        totals = {}
        for tag in self.data["tags"].values():
            row = totals.setdefault(tag["app"], dict.fromkeys(VERDICTS, 0))
            row[tag["verdict"]] += tag["secs"]
        if not totals:
            self.note("Tag a session in Today to see your summary.")
            return 
        self.note("All tagged sessions so far")
        for app, row in sorted(totals.items(), key=lambda t: -t[1]["Drifted"]):
            parts = ", ".join(f"{v} {length(row[v])}" for v in VERDICTS if row[v])
            self.note(f"{app}\n{parts}")
            
            
if __name__ == "__main__":
    PhoneWhyApp().run()
    
