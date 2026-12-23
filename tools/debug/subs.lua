-- Beside warp.lua: a shot of every subtitle of the movie or ending that plays, "line_<number of the line>.png", taken
-- WAIT frames after it came up, and "SUB <line> <time>" in the log. Stops when the file is gone again (the movie ended)
-- or behind the last line. HEAD = first and last time of the wanted file's first line, as one number. Used by tools/debug/subcheck.py; what it reads: asm/subs.asm.
local mem = PCSX.getMemPtr()
local function u8(a) return mem[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local SUBS, NOW = 0x800CD4E8, 0x800CD4F4
local WAIT = 14  -- a movie frame is read four frames before it is shown, and stays for four

local line, since, seen, played = -1, 0, 0, false
L.on_frame(function(n)
  if n < 400 then return end
  local file = u32(SUBS)
  local ours = file >= 0x800EB180 and file < 0x80200000
  if ours and not played and HEAD and u32(file + 8) ~= HEAD then return end  -- another movie on the way to the scene
  if not ours then
    if played then L.log("SUBS end after " .. seen .. " lines, frame " .. n); L.stop() end
    return
  end
  if not played then L.log("SUBS file " .. string.format("%08X", file) .. " frame " .. n) end
  played = true
  local count, now, at = u16(file), u32(NOW), -1
  for k = 0, count - 1 do
    if now >= u16(file + 8 + 8 * k) and now <= u16(file + 10 + 8 * k) then at = k end
  end
  if at ~= line then line, since = at, n end
  if line >= 0 and n - since == WAIT then
    L.shot(string.format("line_%02d.png", line))
    L.log("SUB " .. line .. " " .. now)
    seen = seen + 1
  end
  if line == count - 1 and n - since == WAIT + 6 then L.log("SUBS all " .. seen .. " lines, frame " .. n); L.stop() end
end)
