import wx
import time
import threading
import winsound
import os
import wave
import sys

# ================== إعداد مسار الأصوات للـ EXE الخارجي ==================
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SOUNDS_DIR = os.path.join(BASE_DIR, "saunds")

def play_sound(filename, sync=False):
    path = os.path.join(SOUNDS_DIR, filename)
    if os.path.exists(path):
        flags = winsound.SND_FILENAME
        if not sync:
            flags |= winsound.SND_ASYNC
        winsound.PlaySound(path, flags)

def get_wav_duration(path):
    try:
        with wave.open(path, 'rb') as w:
            return w.getnframes() / w.getframerate()
    except: return 5

# ================== الشاشة الرئيسية (مع إضافة العلامة المائية) ==================
class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="تطبيق اللياقة", size=(400,350)) # زدت الارتفاع قليلاً للعلامة المائية
        panel = wx.Panel(self)
        panel.SetBackgroundColour("black")

        title = wx.StaticText(panel, label="اختر الوضع:")
        title.SetForegroundColour("white")

        run_btn = wx.Button(panel, label="مؤقت الجري", size=(150,50))
        push_btn = wx.Button(panel, label="عداد الضغطات", size=(150,50))

        # العلامة المائية الخاصة بك
        dev_label = wx.StaticText(panel, label="تم تطوير هذا التطبيق من قبل FOUAD DEV")
        dev_label.SetForegroundColour(wx.Colour(150, 150, 150)) # لون رمادي هادئ
        font = wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        dev_label.SetFont(font)

        run_btn.Bind(wx.EVT_BUTTON, lambda e: self.open_run())
        push_btn.Bind(wx.EVT_BUTTON, lambda e: self.open_push())

        s = wx.BoxSizer(wx.VERTICAL)
        s.AddStretchSpacer()
        s.Add(title, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        s.Add(run_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        s.Add(push_btn, 0, wx.ALIGN_CENTER)
        s.AddStretchSpacer()
        
        # إضافة العلامة المائية في أسفل القائمة
        s.Add(dev_label, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)

        panel.SetSizer(s)
        self.Centre()
        self.Show()

    def open_run(self):
        self.Hide()
        RunTimerFrame(self)

    def open_push(self):
        self.Hide()
        PushupFrame(self)

# ================== مؤقت الجري ==================
class RunTimerFrame(wx.Frame):
    def __init__(self, main_frame):
        super().__init__(None, title="مؤقت الجري", size=(500,400))
        self.main_frame = main_frame
        panel = wx.Panel(self)
        panel.SetBackgroundColour("black")

        self.running = False
        self.total_seconds = 0
        self.remaining_seconds = 0
        self.half_played = False

        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_tick, self.timer)

        self.min_input = wx.TextCtrl(panel, value="0", size=(60,-1))
        self.sec_input = wx.TextCtrl(panel, value="0", size=(60,-1))
        
        self.min_input.Bind(wx.EVT_TEXT, self.preview)
        self.sec_input.Bind(wx.EVT_TEXT, self.preview)

        min_lbl = wx.StaticText(panel, label="دقائق")
        sec_lbl = wx.StaticText(panel, label="ثواني")
        for l in (min_lbl, sec_lbl): l.SetForegroundColour("white")

        self.time_label = wx.StaticText(panel, label="00:00")
        self.time_label.SetForegroundColour("white")
        self.time_label.SetFont(wx.Font(100, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.big_text = wx.StaticText(panel, label="")
        self.big_text.SetForegroundColour("white")
        self.big_text.SetFont(wx.Font(80, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        self.big_text.Hide()

        self.start_btn = wx.Button(panel, label="ابدأ", size=(140,45))
        self.start_btn.Bind(wx.EVT_BUTTON, self.on_start)

        back_btn = wx.Button(panel, label="رجوع")
        back_btn.Bind(wx.EVT_BUTTON, self.go_back)

        input_s = wx.BoxSizer(wx.HORIZONTAL)
        input_s.Add(min_lbl, 0, wx.RIGHT|wx.ALIGN_CENTER, 5)
        input_s.Add(self.min_input, 0, wx.RIGHT, 20)
        input_s.Add(sec_lbl, 0, wx.RIGHT|wx.ALIGN_CENTER, 5)
        input_s.Add(self.sec_input)

        main = wx.BoxSizer(wx.VERTICAL)
        main.AddStretchSpacer()
        main.Add(input_s, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        main.Add(self.big_text, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        main.Add(self.time_label, 0, wx.ALIGN_CENTER | wx.BOTTOM, 20)
        main.Add(self.start_btn, 0, wx.ALIGN_CENTER | wx.BOTTOM, 10)
        main.Add(back_btn, 0, wx.ALIGN_CENTER)
        main.AddStretchSpacer()

        panel.SetSizer(main)
        self.Centre()
        self.Show()

    def preview(self, event):
        if not self.running:
            try:
                m = int(self.min_input.GetValue()) if self.min_input.GetValue() else 0
                s = int(self.sec_input.GetValue()) if self.sec_input.GetValue() else 0
                self.time_label.SetLabel(f"{m:02d}:{s:02d}")
            except: pass

    def on_start(self, event):
        label = self.start_btn.GetLabel()
        if label == "ابدأ":
            try:
                m, s = int(self.min_input.GetValue()), int(self.sec_input.GetValue())
                self.total_seconds = m * 60 + s
                if self.total_seconds <= 0: return
            except: return
            self.remaining_seconds = self.total_seconds
            self.half_played = False
            self.start_btn.Disable()
            threading.Thread(target=self.start_sequence, daemon=True).start()
        elif label == "توقف":
            self.timer.Stop()
            self.start_btn.SetLabel("استمرار")
        elif label == "استمرار":
            self.timer.Start(1000)
            self.start_btn.SetLabel("توقف")

    def start_sequence(self):
        wx.CallAfter(self.time_label.Hide)
        wx.CallAfter(self.big_text.Show)
        texts = ["استعد", "سنبدأ بعد", "3", "2", "1", "0", "انطلق"]
        path = os.path.join(SOUNDS_DIR, "startTimer.wav")
        step = get_wav_duration(path) / len(texts)
        play_sound("startTimer.wav")
        for t in texts:
            wx.CallAfter(self.big_text.SetLabel, t)
            time.sleep(step)
        wx.CallAfter(self.big_text.Hide)
        wx.CallAfter(self.time_label.Show)
        wx.CallAfter(self.update_time)
        wx.CallAfter(self.timer.Start, 1000)
        self.running = True
        wx.CallAfter(self.start_btn.SetLabel, "توقف")
        wx.CallAfter(self.start_btn.Enable)

    def on_tick(self, event):
        if self.remaining_seconds > 0:
            self.remaining_seconds -= 1
            self.update_time()
            if not self.half_played and self.remaining_seconds == self.total_seconds // 2:
                self.half_played = True
                play_sound("halfSpide.wav")
        else:
            self.timer.Stop()
            self.running = False
            play_sound("EndingTimer.wav")
            self.start_btn.SetLabel("ابدأ")

    def update_time(self):
        m, s = self.remaining_seconds // 60, self.remaining_seconds % 60
        self.time_label.SetLabel(f"{m:02d}:{s:02d}")

    def go_back(self, event):
        self.Destroy()
        self.main_frame.Show()

# ================== عداد الضغطات ==================
class PushupFrame(wx.Frame):
    def __init__(self, main_frame):
        super().__init__(None, title="عداد الضغطات", size=(500,500))
        self.main_frame = main_frame
        panel = wx.Panel(self)
        panel.SetBackgroundColour("black")
        self.total, self.current, self.phase, self.is_running = 0, 0, "down", False

        self.timer15 = wx.StaticText(panel, label="")
        self.timer15.SetForegroundColour("white")
        self.timer15.SetFont(wx.Font(60, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.count_label = wx.StaticText(panel, label="0")
        self.count_label.SetForegroundColour("white")
        self.count_label.SetFont(wx.Font(100, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.big_text = wx.StaticText(panel, label="")
        self.big_text.SetForegroundColour("white")
        self.big_text.SetFont(wx.Font(60, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))

        self.input = wx.TextCtrl(panel, value="5", size=(80,-1))
        lbl = wx.StaticText(panel, label="عدد الضغطات")
        lbl.SetForegroundColour("white")

        self.start_btn = wx.Button(panel, label="ابدأ", size=(140,45))
        self.start_btn.Bind(wx.EVT_BUTTON, self.start)
        back_btn = wx.Button(panel, label="رجوع")
        back_btn.Bind(wx.EVT_BUTTON, self.go_back)

        s = wx.BoxSizer(wx.VERTICAL)
        s.Add(self.timer15, 0, wx.ALIGN_LEFT|wx.ALL, 10)
        s.AddStretchSpacer()
        row = wx.BoxSizer(wx.HORIZONTAL); row.Add(lbl, 0, wx.RIGHT|wx.ALIGN_CENTER, 10); row.Add(self.input)
        s.Add(row, 0, wx.ALIGN_CENTER|wx.BOTTOM, 20)
        s.Add(self.big_text, 0, wx.ALIGN_CENTER|wx.BOTTOM, 10)
        s.Add(self.count_label, 0, wx.ALIGN_CENTER|wx.BOTTOM, 20)
        s.Add(self.start_btn, 0, wx.ALIGN_CENTER); s.Add(back_btn, 0, wx.ALIGN_CENTER|wx.TOP, 10)
        s.AddStretchSpacer(); panel.SetSizer(s)
        self.Centre(); self.Show()

    def start(self, event):
        try: self.total = int(self.input.GetValue())
        except: return
        self.current, self.is_running = 0, True
        self.start_btn.Disable()
        threading.Thread(target=self.ready_sequence, daemon=True).start()

    def ready_sequence(self):
        sequence = [("استعد", 0.8), ("سنبدأ", 0.8), ("التمرين", 0.8), ("بعد", 0.8), ("3", 1), ("2", 1), ("1", 1), ("0", 1), ("انطلق", 1.2)]
        play_sound("poshAppseStart.wav")
        for text, delay in sequence:
            if not self.is_running: return
            wx.CallAfter(self.big_text.SetLabel, text); time.sleep(delay)
        self.phase = "down"; self.workout_loop()

    def workout_loop(self):
        if not self.is_running: return
        if self.current >= self.total:
            wx.CallAfter(self.big_text.SetLabel, "انتهى التمرين"); play_sound("endingPoshAppse.wav"); wx.CallAfter(self.start_btn.Enable); return
        if self.phase == "down":
            wx.CallAfter(self.big_text.SetLabel, "نزول"); play_sound("poshAppseDowne.wav"); self.count_15("up")
        else:
            wx.CallAfter(self.big_text.SetLabel, "صعود"); play_sound("poshAppseUp.wav"); self.count_15("down", True)

    def count_15(self, next_phase, add_count=False):
        for i in range(4, 0, -1):
            if not self.is_running: return
            wx.CallAfter(self.timer15.SetLabel, str(i)); winsound.Beep(600, 120); time.sleep(1)
        wx.CallAfter(self.timer15.SetLabel, "")
        if add_count:
            self.current += 1; wx.CallAfter(self.count_label.SetLabel, str(self.current)); winsound.Beep(1200, 300)
        self.phase = next_phase; self.workout_loop()

    def go_back(self, event):
        self.is_running = False; self.Destroy(); self.main_frame.Show()

if __name__ == "__main__":
    app = wx.App(); MainFrame()
    app.MainLoop()