-- Which code asks for text, and when: one line per frame and call site of the text lookup, with the first letters it
-- got; for option mode also the caller of the routine that draws a line (80088BC0). Shows labels that are looked up
-- once and then stay on the screen: those need F_PIN in asm/text.asm.
--   emu.py CUE --out DIR --debugger --state-in S --route-str "..." --script tools/debug/textcalls.lua
local frame, seen, order = 0, {}, {}

local function flush()
  for _, key in ipairs(order) do
    local s = seen[key]
    L.log(string.format("TEXT f%d %s x%d %s", frame, key, s.n, s.text))
  end
  seen, order = {}, {}
end

local mem = PCSX.getMemPtr()
local function u32(a)
  a = a % 0x200000
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end

L.on_exec(0x80019A7C, function()
  if L.frame ~= frame then flush(); frame = L.frame end
  local r = PCSX.getRegisters().GPR.n
  local ra = tonumber(r.ra) % 2 ^ 32
  local key = string.format("%08X", ra)
  if ra == 0x80088C30 then key = key .. string.format(" from %08X", u32(tonumber(r.sp) % 2 ^ 32 + 0x2C)) end
  if not seen[key] then seen[key] = { n = 0, text = "" }; order[#order + 1] = key end
  local s = seen[key]
  s.n = s.n + 1
  local c = tonumber(r.a1) % 65536
  if #s.text < 60 then
    for _, b in ipairs({ c % 256, math.floor(c / 256) }) do
      s.text = s.text .. (b >= 0x20 and b < 0x7F and string.char(b) or ".")
    end
  end
end)
