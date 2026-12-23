-- Which routines turn text into glyphs, when, and what they read. Runs beside warp.lua, needs --debugger:
--   emu.py CUE --out DIR --debugger --script tools/debug/callers.lua --script tools/debug/warp.lua --var "SCENE='battle_items'" --var STOP=1
-- Logs "GLYPH f<frame> <return address> x<calls that frame> <codes>" for every caller of the glyph lookup (80019A7C),
-- and "FONTAREA ..." for a LoadImage that writes over the font's place in VRAM (960,256 64x256).

local mem = PCSX.getMemPtr()
local function u16(a) return mem[a % 0x200000] + mem[(a + 1) % 0x200000] * 256 end
local frame, seen, order = -1, {}, {}

local function flush()
  for _, ra in ipairs(order) do
    local s = seen[ra]
    L.log(string.format("GLYPH f%d %08X x%d %s", frame, ra, s.n, table.concat(s.codes, " ")))
  end
  seen, order = {}, {}
end

L.on_exec(0x80019A7C, function()
  if L.frame ~= frame then flush(); frame = L.frame end
  local r = PCSX.getRegisters().GPR.n
  local ra = tonumber(r.ra) % 2 ^ 32
  if not seen[ra] then seen[ra] = { n = 0, codes = {} }; order[#order + 1] = ra end
  local s = seen[ra]
  s.n = s.n + 1
  local c = tonumber(r.a1) % 65536
  if #s.codes < 40 then s.codes[#s.codes + 1] = string.format("%02X%02X", c % 256, math.floor(c / 256)) end
end)

L.on_exec(0x8009EEA0, function()
  local r = PCSX.getRegisters().GPR.n
  local p = tonumber(r.a0) % 2 ^ 32
  local x, y, w, h = u16(p), u16(p + 2), u16(p + 4), u16(p + 6)
  if x + w > 960 and y + h > 256 then
    L.log(string.format("FONTAREA f%d from %08X rect %d,%d %dx%d", L.frame, tonumber(r.ra) % 2 ^ 32, x, y, w, h))
  end
end)
