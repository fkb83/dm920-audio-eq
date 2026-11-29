# -*- coding: utf-8 -*-
# Level meter L/R and compressor gain reduction on the front display (DM920 colour LCD, 400x240).
#
# Bars = RMS (about 300 ms integration, AES17 dBFS: a full-scale sine reads 0)
# Line = sample peak, held 1 s, then falling 20 dB in 1.7 s (IEC 60268-18)
# Scale -50 ... 0 dBFS, green up to -20, yellow up to -6, red above.
# Below the scale (where the programme progress bar was): the compressor's gain reduction, growing from
# the right edge to the left like the GR meter of a rack compressor. Full width = the most the current
# compressor setting can reduce (6/10/15 dB), so the bar is easy to read.
# The values come from the kernel module (/proc/dm920eq/meter), measured behind EQ and compressor.
#
# No system file is changed: the display screens of the loaded skin are patched in memory (channel
# name a bit higher, meter below it covering the progress bar, name/clock/remaining time in white),
# and this module registers itself as the renderer "DM920LevelMeter".
import sys

from enigma import eCanvas, eRect, eSize, eTimer, gRGB, gFont, RT_HALIGN_CENTER, RT_HALIGN_RIGHT, RT_HALIGN_LEFT, RT_VALIGN_CENTER
from Components.Renderer.Renderer import Renderer
from Components.Renderer.Label import Label

METER = "/proc/dm920eq/meter"
DB_MIN, DB_MAX = -50.0, 0.0
TICKS = (-40, -30, -20, -10, -6, -3, 0)
NONE = -100.0
FPS_MS = 100      # each display update costs ~20 ms CPU (full-frame transfer to the display): 10 per second
MIN_STEP = 2      # px (1/4 dB): smaller RMS changes are not drawn

# zones: (from dB, to dB, lit colour, dark colour)
ZONES = (
	(-50.0, -20.0, (0x20, 0xd0, 0x40), (0x06, 0x2a, 0x0c)),
	(-20.0, -6.0, (0xf0, 0xc8, 0x10), (0x34, 0x2a, 0x04)),
	(-6.0, 0.0, (0xf0, 0x28, 0x20), (0x38, 0x08, 0x06)),
)
GR_LIT, GR_DARK = (0xff, 0x78, 0x10), (0x30, 0x16, 0x04)
BG = (0, 0, 0)
SCALE_FG = (0x90, 0x90, 0x90)
GR_LABEL_ON, GR_LABEL_OFF = (0xb0, 0x80, 0x50), (0x60, 0x60, 0x60)

# canvas layout (height 89)
BAR_H, BAR_GAP = 20, 3
SCALE_Y = 2 * BAR_H + BAR_GAP + 1     # 44
GR_Y, GR_H = 63, 22
GR_TEXT_R = 210                       # the label lives in [0, GR_TEXT_R) of the reduction bar

# geometry of the patched display screens (400x240, id 3)
NAME_ORIG = ("0,0", "400,145")
NAME_NEW = "400,92"
METER_POS, METER_SIZE = "0,94", "400,89"   # covers the progress bar (10,150 380x33)
WHITE = "#00ffffff"
NAME_FONT_SIZES = (62, 56, 50, 44, 40, 36, 32, 28)   # long channel names get a smaller font to fit

_enabled = [True]


def _rgb(c):
	return gRGB(c[0], c[1], c[2])


MAXRED_DB = {"1": 6.0, "2": 10.0, "3": 15.0}    # compressor settings light/medium/strong


def read_meter():
	"""(l_rms, l_peak, r_rms, r_peak, reduction_db, compressor_active, max_reduction_db); levels NONE
	when nothing plays; None if no module"""
	try:
		f = open(METER)
		v = [int(x) for x in f.read().split()]
		f.close()
		v += [0] * (7 - len(v))
		try:
			from Components.config import config
			maxred = MAXRED_DB.get(config.plugins.hardwareeq.agc.value, 10.0)
		except Exception:
			maxred = 10.0
		return (v[0] / 100.0, v[1] / 100.0, v[2] / 100.0, v[3] / 100.0, v[5] / 100.0, v[6] != 0, maxred)
	except Exception:
		return None


class DM920LevelMeter(Renderer):
	GUI_WIDGET = eCanvas

	def __init__(self):
		Renderer.__init__(self)
		self.timer = eTimer()
		try:
			self.timer_conn = self.timer.timeout.connect(self.tick)
		except AttributeError:
			self.timer.callback.append(self.tick)
		self.state = [(0, 0), (0, 0)]
		self.gr = (0, None, 0)
		self.gr_label = False
		self.w = self.h = 0
		self.cols = [(_rgb(z[2]), _rgb(z[3])) for z in ZONES]

	def changed(self, what):
		pass                                  # driven by its own timer, the source is just a dummy

	def applySkin(self, desktop, parent):
		ret = Renderer.applySkin(self, desktop, parent)
		s = self.instance.size()
		self.w, self.h = s.width(), s.height()
		self.instance.setSize(eSize(self.w, self.h))
		self.font = gFont("Regular", 13)
		self.grfont = gFont("Regular", 16)
		self.draw_static()
		if not _enabled[0]:
			self.instance.hide()
		return ret

	def preWidgetRemove(self, instance):
		self.timer.stop()

	def onShow(self):
		Renderer.onShow(self)
		self.set_enabled(_enabled[0])

	def onHide(self):
		Renderer.onHide(self)
		self.timer.stop()

	def set_enabled(self, on):
		if not self.instance:
			return
		if on:
			self.instance.show()
			if not getattr(self, "suspended", True):
				self.timer.start(FPS_MS, False)
		else:
			self.timer.stop()
			self.instance.hide()

	def x(self, db):
		if db <= DB_MIN:
			return 0
		if db >= DB_MAX:
			return self.w
		return int(round((db - DB_MIN) / (DB_MAX - DB_MIN) * self.w))

	def draw_static(self):
		c = self.instance
		c.clear(_rgb(BG))
		fg, bg = _rgb(SCALE_FG), _rgb(BG)
		y = SCALE_Y
		for t in TICKS:
			xt = min(self.x(t), self.w - 1)
			c.fillRect(eRect(xt - (1 if t == 0 else 0), y, 1, 3), fg)
			txt = "%d" % t
			if t == 0:
				c.writeText(eRect(self.w - 32, y + 2, 30, 13), fg, bg, self.font, txt, RT_HALIGN_RIGHT | RT_VALIGN_CENTER)
			else:
				c.writeText(eRect(xt - 15, y + 2, 30, 13), fg, bg, self.font, txt, RT_HALIGN_CENTER | RT_VALIGN_CENTER)
		c.writeText(eRect(0, y + 2, 40, 13), fg, bg, self.font, "dBFS", RT_HALIGN_LEFT | RT_VALIGN_CENTER)
		self.state = [(0, 0), (0, 0)]
		for i in (0, 1):
			self.fill(i * (BAR_H + BAR_GAP), 0, self.w, False)
		self.gr = (0, None, 0)
		self.draw_gr(0, False, 0)

	# ---- level bars ----

	def fill(self, y, a, b, lit):
		"""fill [a, b) of the bar at y with the zone colours, lit or dark"""
		if b <= a:
			return
		for (z0, z1, l, d), (cl, cd) in zip(ZONES, self.cols):
			x0, x1 = max(a, self.x(z0)), min(b, self.x(z1))
			if x1 > x0:
				self.instance.fillRect(eRect(x0, y, x1 - x0, BAR_H), cl if lit else cd)

	def zone_col(self, xpos):
		for (z0, z1, l, d), (cl, cd) in zip(ZONES, self.cols):
			if xpos <= self.x(z1):
				return cl
		return self.cols[-1][0]

	def draw_bar(self, i, xr, xp):
		"""Only repaints what changed: every display update costs time.
		xr: end of the RMS bar (0 = empty), xp: right edge of the peak line (0 = none)"""
		y = i * (BAR_H + BAR_GAP)
		oxr, oxp = self.state[i]
		if xr > oxr:
			self.fill(y, oxr, xr, True)
		elif xr < oxr:
			self.fill(y, xr, oxr, False)
		if xp != oxp or (oxp and min(oxr, xr) < oxp and max(oxr, xr) > oxp - 3):
			if oxp:                              # restore what was under the old line
				a, b = oxp - 3, oxp
				self.fill(y, a, min(b, xr), True)
				self.fill(y, max(a, xr), b, False)
			if xp:
				self.instance.fillRect(eRect(xp - 3, y, 3, BAR_H), self.zone_col(xp - 1))
		self.state[i] = (xr, xp)

	# ---- compressor gain reduction ----

	def gr_label_draw(self, active, maxred):
		c = self.instance
		c.fillRect(eRect(0, GR_Y, GR_TEXT_R, GR_H), _rgb(GR_DARK))
		txt = ("Kompressor  0 bis -%g dB" % maxred) if active else "Kompressor aus"
		c.writeText(eRect(6, GR_Y, GR_TEXT_R - 6, GR_H), _rgb(GR_LABEL_ON if active else GR_LABEL_OFF), _rgb(GR_DARK),
			self.grfont, txt, RT_HALIGN_LEFT | RT_VALIGN_CENTER)
		self.gr_label = True

	def draw_gr(self, px, active, maxred):
		"""bar from the right edge, px = reduction in pixels (full width = maxred)"""
		c = self.instance
		opx, oactive, omax = self.gr
		if active != oactive or maxred != omax:   # (re)draw everything incl. the label
			c.fillRect(eRect(0, GR_Y, self.w, GR_H), _rgb(GR_DARK))
			self.gr_label = False
			opx = 0
		if px > opx:
			c.fillRect(eRect(self.w - px, GR_Y, px - opx, GR_H), _rgb(GR_LIT))
		elif px < opx:
			c.fillRect(eRect(self.w - opx, GR_Y, opx - px, GR_H), _rgb(GR_DARK))
		if self.w - px < GR_TEXT_R:
			self.gr_label = False                # the bar covers (part of) the label
		elif not self.gr_label:
			self.gr_label_draw(active, maxred)
		self.gr = (px, active, maxred)

	def tick(self):
		v = read_meter()
		if v is None:
			v = (NONE, NONE, NONE, NONE, 0.0, False, 0.0)
		for i in (0, 1):
			rms, peak = v[2 * i], v[2 * i + 1]
			xr = self.x(rms) if rms > NONE else 0
			xp = max(3, self.x(peak)) if peak > NONE and peak > DB_MIN else 0
			oxr, oxp = self.state[i]
			if xp != oxp or abs(xr - oxr) >= MIN_STEP or (xr == 0) != (oxr == 0):
				self.draw_bar(i, xr, xp)
		active, maxred = v[5], v[6]
		px = 0
		if active and maxred > 0:
			px = min(self.w, int(round(v[4] / maxred * self.w)))
			if v[4] < 0.2:
				px = 0                           # below 0.2 dB: nothing to see
		if (px, active, maxred) != self.gr:
			self.draw_gr(px, active, maxred)


class DM920NameLabel(Label):
	"""channel name label that shrinks its font until the name fits into the (lowered) label height"""

	def changed(self, what):
		Label.changed(self, what)
		self.fit()

	def fit(self):
		inst = self.instance
		if inst is None:
			return
		face, size = _name_font[0]
		sizes = [x for x in NAME_FONT_SIZES if x <= size] or [size] if _enabled[0] else [size]
		for fs in sizes:
			inst.setFont(gFont(face, fs))
			if not _enabled[0] or inst.calculateSize().height() <= inst.size().height():
				break


_name_font = [("Regular", 62)]


# ---- skin patch ----

def _convs(w):
	return [((c.get("type") or ""), (c.text or "").strip()) for c in w.findall("convert")]


def _role(w):
	"""which of the patched display widgets this is"""
	if w.tag != "widget":
		return None
	cv = _convs(w)
	if w.get("render") in ("Label", "DM920NameLabel") and ("ServiceName", "Name") in cv:
		return "name"
	if w.get("render") == "Label" and any(t == "ClockToText" for t, a in cv):
		return "clock"
	if w.get("render") == "Label" and ("EventTime", "Remaining") in cv:
		return "remaining"
	return None


_patched = []      # [(element, role, original attributes)] of the patched screens


def patch_skins():
	"""Adds the meter below the channel name in the colour-display screens (id 3) that show the name
	full-width at the top (Newnigma2 layout). Returns the patched screen names."""
	import skin
	import xml.etree.cElementTree as ET
	done = []
	for path, dom in skin.dom_skins:
		for scr in dom.findall("screen"):
			name = scr.get("name", "")
			if scr.get("id") != "3" or not (name.startswith("InfoBarSummary") or name.startswith("ChannelSelectionSummary")):
				continue
			if any(w.get("render") == "DM920LevelMeter" for w in scr.findall("widget")):
				continue
			kids = list(scr)
			names = [w for w in kids if _role(w) == "name" and (w.get("position"), w.get("size")) == NAME_ORIG]
			if not names:
				continue
			m = ET.Element("widget", {"source": "global.CurrentTime", "render": "DM920LevelMeter",
				"position": METER_POS, "size": METER_SIZE, "zPosition": "30"})
			scr.insert(kids.index(names[0]) + 1, m)
			for w in kids:
				r = _role(w)
				if r:
					_patched.append((w, r, {"size": w.get("size"), "foregroundColor": w.get("foregroundColor"),
						"render": w.get("render")}))
					if r == "name" and w.get("font"):
						try:
							face, fs = w.get("font").split(";")
							_name_font[0] = (face, int(fs))
						except ValueError:
							pass
			done.append(name)
	_layout(_enabled[0])
	return done


def _attrs(role, orig, on):
	"""skin attributes of a patched widget with the meter on/off"""
	if not on:
		return orig
	a = dict(orig)
	a["foregroundColor"] = WHITE
	if role == "name":
		a["size"] = NAME_NEW
		a["render"] = "DM920NameLabel"
	return a


def _layout(on):
	_enabled[0] = bool(on)
	for w, role, orig in _patched:
		for k, v in _attrs(role, orig, on).items():
			if v is None:
				if k in w.attrib:
					del w.attrib[k]
			else:
				w.set(k, v)


_session = [None]
_seen = [0]


def register(session, on):
	"""make "render=DM920LevelMeter" resolvable without a file in Components/Renderer, and patch the
	display screens - also those of skin files loaded later (hook on skin.lookupScreen)"""
	import Components.Renderer
	import skin
	mod = sys.modules[__name__]
	for n in ("DM920LevelMeter", "DM920NameLabel"):
		sys.modules["Components.Renderer." + n] = mod
		setattr(Components.Renderer, n, mod)
	_session[0] = session
	_layout(on)
	if not getattr(skin, "_dm920_meter_hook", False):
		orig = skin.lookupScreen

		def lookupScreen(name, style_id):
			if len(skin.dom_skins) != _seen[0]:
				_seen[0] = len(skin.dom_skins)
				patch_skins()
			return orig(name, style_id)
		skin.lookupScreen = lookupScreen
		skin._dm920_meter_hook = True


def _summaries(session):
	out = []
	for s in [getattr(session, "summary", None)] + list(getattr(session, "summary_stack", [])):
		if s is not None and s not in out:
			out.append(s)
	return out


def _widget_role(r):
	"""role of a live Label renderer, recognised by its source/converter chain"""
	try:
		src = r.source
		chain = []
		while src is not None and len(chain) < 4:
			chain.append(src.__class__.__name__)
			src = getattr(src, "source", None)
	except Exception:
		return None
	if "ServiceName" in chain:
		return "name"
	if "ClockToText" in chain:
		return "clock"
	if "RemainingToText" in chain:
		return "remaining"
	return None


def set_enabled(on):
	"""switch the meter on/off live: shows/hides it, moves the name label and sets the colours back"""
	if bool(on) == _enabled[0] and _patched:
		return
	_layout(on)
	session = _session[0]
	if session is None:
		return
	import skin
	origs = {}
	for w, role, orig in _patched:
		origs.setdefault(role, orig)
	for s in _summaries(session):
		rs = getattr(s, "renderer", [])
		if not any(isinstance(r, DM920LevelMeter) for r in rs):
			continue
		for r in rs:
			if isinstance(r, DM920LevelMeter):
				r.set_enabled(on)
				continue
			role = isinstance(r, Label) and r.instance is not None and _widget_role(r)
			if not role or role not in origs:
				continue
			a = _attrs(role, origs[role], on)
			if a.get("foregroundColor"):
				r.instance.setForegroundColor(skin.parseColor(a["foregroundColor"]))
			if role == "name" and a.get("size"):
				w, h = [int(x) for x in a["size"].split(",")]
				r.instance.resize(eSize(w, h))
			if hasattr(r, "fit"):
				r.fit()


# ---- display while the HDMI input plays ----

from Screens.Screen import Screen
from Components.Sources.StaticText import StaticText


class DM920HdmiSummary(Screen):
	"""front display for the HDMI input: "HDMI-Input" instead of the channel name, the meters, the clock"""
	skin = ("""<screen name="DM920HdmiSummary" position="0,0" size="400,240" id="3">
		<widget source="title" render="Label" position="0,0" size="400,92" font="Regular;62" foregroundColor="#00ffffff" halign="center" valign="center" transparent="1" />
		<widget source="global.CurrentTime" render="DM920LevelMeter" position="0,94" size="400,89" zPosition="30" />
		<widget source="global.CurrentTime" render="Label" position="5,185" size="150,60" font="LCD_NN;64" foregroundColor="#00ffffff" halign="center" transparent="1">
			<convert type="ClockToText">Format:%H:%M</convert>
		</widget>
	</screen>""", """<screen name="DM920HdmiSummary" position="0,0" size="132,64" id="1">
		<widget source="title" render="Label" position="0,0" size="132,64" font="Regular;22" halign="center" valign="center" />
	</screen>""")

	def __init__(self, session, parent):
		Screen.__init__(self, session, parent=parent)
		self["title"] = StaticText("HDMI-Input")

	def setText(self, *args, **kwargs):
		pass                                  # HdmiMain writes (text, line) here; we show our own title


def _hdmi_create_summary(self):
	return DM920HdmiSummary


def patch_hdmi_screen(module):
	"""give the Newnigma2 HDMI-input screen (HdmiMain) our display screen"""
	cls = getattr(module, "HdmiMain", None) if module is not None else None
	if cls is None or getattr(cls, "_dm920_summary", False):
		return cls is not None
	cls.createSummary = _hdmi_create_summary
	cls._dm920_summary = True
	return True
