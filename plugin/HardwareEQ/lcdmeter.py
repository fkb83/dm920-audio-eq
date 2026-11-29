# -*- coding: utf-8 -*-
# Level meter L/R on the front display (DM920 colour LCD, 400x240), below the channel name.
#
# Bar  = RMS (about 300 ms integration, AES17 dBFS: a full-scale sine reads 0)
# Line = sample peak, held 1 s, then falling 20 dB in 1.7 s (IEC 60268-18)
# Scale -50 ... 0 dBFS, green up to -12, yellow up to -3, red above.
# The values come from the kernel module (/proc/dm920eq/meter), measured behind EQ and ad brake.
#
# No system file is changed: at session start the display screens of the loaded skin are patched in
# memory (name label a bit lower, meter widget below it), and this module registers itself as the
# renderer "DM920LevelMeter".
import sys

from enigma import eCanvas, eRect, eSize, eTimer, gRGB, gFont, RT_HALIGN_CENTER, RT_HALIGN_RIGHT, RT_HALIGN_LEFT, RT_VALIGN_CENTER
from Components.Renderer.Renderer import Renderer

METER = "/proc/dm920eq/meter"
DB_MIN, DB_MAX = -50.0, 0.0
TICKS = (-40, -30, -20, -12, -6, -3, 0)
NONE = -100.0
FPS_MS = 100      # each display update costs ~20 ms CPU (full-frame transfer to the display): 10 per second
MIN_STEP = 2      # px (1/4 dB): smaller RMS changes are not drawn

# zones: (from dB, to dB, lit colour, dark colour)
ZONES = (
	(-50.0, -12.0, (0x20, 0xd0, 0x40), (0x06, 0x2a, 0x0c)),
	(-12.0, -3.0, (0xf0, 0xc8, 0x10), (0x34, 0x2a, 0x04)),
	(-3.0, 0.0, (0xf0, 0x28, 0x20), (0x38, 0x08, 0x06)),
)
BG = (0, 0, 0)
SCALE_FG = (0x90, 0x90, 0x90)

# geometry of the patched display screens (400x240, id 3)
NAME_ORIG = ("0,0", "400,145")
NAME_NEW = ("0,0", "400,92")
METER_POS, METER_SIZE = "0,94", "400,54"

_instances = []
_enabled = [True]


def _rgb(c):
	return gRGB(c[0], c[1], c[2])


def read_meter():
	"""(l_rms, l_peak, r_rms, r_peak) in dBFS, NONE when nothing plays; None if no module"""
	try:
		f = open(METER)
		v = f.read().split()
		f.close()
		return tuple(int(x) / 100.0 for x in v[:4])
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
		self.w = self.h = 0
		self.cols = [(_rgb(z[2]), _rgb(z[3])) for z in ZONES]

	def changed(self, what):
		pass                                  # driven by its own timer, the source is just a dummy

	def applySkin(self, desktop, parent):
		ret = Renderer.applySkin(self, desktop, parent)
		s = self.instance.size()
		self.w, self.h = s.width(), s.height()
		self.instance.setSize(eSize(self.w, self.h))
		self.bar_h = max(6, (self.h - 14 - 3) // 2)
		self.scale_y = 2 * self.bar_h + 3
		self.font = gFont("Regular", 13)
		self.draw_static()
		if not _enabled[0]:
			self.instance.hide()
		return ret

	def postWidgetCreate(self, instance):
		_instances.append(self)

	def preWidgetRemove(self, instance):
		self.timer.stop()
		if self in _instances:
			_instances.remove(self)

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
		y = self.scale_y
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
			self.fill(i * (self.bar_h + 3), 0, self.w, False)

	def fill(self, y, a, b, lit):
		"""fill [a, b) of the bar at y with the zone colours, lit or dark"""
		if b <= a:
			return
		for (z0, z1, l, d), (cl, cd) in zip(ZONES, self.cols):
			x0, x1 = max(a, self.x(z0)), min(b, self.x(z1))
			if x1 > x0:
				self.instance.fillRect(eRect(x0, y, x1 - x0, self.bar_h), cl if lit else cd)

	def zone_col(self, xpos):
		for (z0, z1, l, d), (cl, cd) in zip(ZONES, self.cols):
			if xpos <= self.x(z1):
				return cl
		return self.cols[-1][0]

	def draw_bar(self, i, xr, xp):
		"""Only repaints what changed: every repainted pixel costs time on the display path.
		xr: end of the RMS bar (0 = empty), xp: right edge of the peak line (0 = none)"""
		y = i * (self.bar_h + 3)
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
				self.instance.fillRect(eRect(xp - 3, y, 3, self.bar_h), self.zone_col(xp - 1))
		self.state[i] = (xr, xp)

	def tick(self):
		v = read_meter()
		if v is None:
			v = (NONE, NONE, NONE, NONE)
		for i in (0, 1):
			rms, peak = v[2 * i], v[2 * i + 1]
			xr = self.x(rms) if rms > NONE else 0
			xp = max(3, self.x(peak)) if peak > NONE and peak > DB_MIN else 0
			oxr, oxp = self.state[i]
			if xp != oxp or abs(xr - oxr) >= MIN_STEP or (xr == 0) != (oxr == 0):
				self.draw_bar(i, xr, xp)


# ---- skin patch ----

def _is_name_label(w):
	if w.tag != "widget" or w.get("render") != "Label":
		return False
	conv = [c for c in w.findall("convert") if c.get("type") == "ServiceName"]
	return bool(conv) and (conv[0].text or "").strip() == "Name"


_name_labels = []      # patched name label elements of the skin (their size follows on/off)


def patch_skins(on):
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
			for i, w in enumerate(list(scr)):
				if _is_name_label(w) and (w.get("position"), w.get("size")) == NAME_ORIG:
					m = ET.Element("widget", {"source": "global.CurrentTime", "render": "DM920LevelMeter",
						"position": METER_POS, "size": METER_SIZE, "zPosition": "10"})
					scr.insert(i + 1, m)
					_name_labels.append(w)
					done.append(name)
					break
	_layout(on)
	return done


def _layout(on):
	_enabled[0] = bool(on)
	for w in _name_labels:
		w.set("size", NAME_NEW[1] if on else NAME_ORIG[1])


_session = [None]
_seen = [0]


def register(session, on):
	"""make "render=DM920LevelMeter" resolvable without a file in Components/Renderer, and patch the
	display screens - also those of skin files loaded later (hook on skin.lookupScreen)"""
	import Components.Renderer
	import skin
	mod = sys.modules[__name__]
	sys.modules["Components.Renderer.DM920LevelMeter"] = mod
	Components.Renderer.DM920LevelMeter = mod
	_session[0] = session
	_layout(on)
	if not getattr(skin, "_dm920_meter_hook", False):
		orig = skin.lookupScreen

		def lookupScreen(name, style_id):
			if len(skin.dom_skins) != _seen[0]:
				_seen[0] = len(skin.dom_skins)
				patch_skins(_enabled[0])
			return orig(name, style_id)
		skin.lookupScreen = lookupScreen
		skin._dm920_meter_hook = True


def _summaries(session):
	out = []
	for s in [getattr(session, "summary", None)] + list(getattr(session, "summary_stack", [])):
		if s is not None and s not in out:
			out.append(s)
	return out


def set_enabled(on):
	"""switch the meter on/off live: shows/hides it and moves the name label back into its place"""
	if bool(on) == _enabled[0] and _name_labels:
		return
	_layout(on)
	session = _session[0]
	if session is None:
		return
	size = NAME_NEW[1] if on else NAME_ORIG[1]
	w, h = [int(x) for x in size.split(",")]
	for s in _summaries(session):
		rs = getattr(s, "renderer", [])
		if not any(isinstance(r, DM920LevelMeter) for r in rs):
			continue
		for r in rs:
			if isinstance(r, DM920LevelMeter):
				r.set_enabled(on)
			elif r.instance is not None and r.__class__.__name__ == "Label":
				p, sz = r.instance.position(), r.instance.size()
				if p.x() == 0 and p.y() == 0 and sz.width() == 400 and sz.height() in (92, 145):
					r.instance.resize(eSize(w, h))
