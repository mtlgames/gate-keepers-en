-- The label cells of the text engine (F_PIN in asm/text.asm): how many of the 672 are pinned at most, and every time a
-- pinned cell is taken for another text (a label still on the screen would turn into letters of a message).
--   emu.py CUE --out DIR --sav CARD --route-str "..." --script tools/debug/pins.lua      -> PINS lines in log.txt
local SEQUENCE, COUNT = 0x800EB180, 672
local SLOTS = SEQUENCE + 8 + 4 * 72 + 256  -- the equ block of asm/text.asm
local mem = PCSX.getMemPtr()
local function u16(a) a = a % 0x200000; return mem[a] + mem[a + 1] * 256 end

local was, most, lost = {}, 0, 0
L.on_frame(function()
  local pinned, gone, cleared = 0, 0, true
  local now = {}
  for i = 0, COUNT - 1 do
    local s = SLOTS + i * 8
    if u16(s + 4) >= 0x8000 then
      pinned = pinned + 1
      now[i] = u16(s) + u16(s + 2) * 65536
      if was[i] then cleared = false end
    end
  end
  for i, hash in pairs(was) do if now[i] ~= hash then gone = gone + 1 end end
  if not cleared and gone > 0 then
    lost = lost + gone
    L.log(string.format("PINS f%d %d pinned cells taken for other text", L.frame, gone))
  end
  was = now
  if pinned > most then
    most = pinned
    L.log(string.format("PINS f%d %d pinned", L.frame, pinned))
  end
end)
