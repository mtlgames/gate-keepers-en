-- Cheat for playtests (play.py SESSION --script tools/debug/cheat.lua --var GOD=1 --var WEAK=1 --var WIN=1). Works only while
-- a battle is being played; no warp, the game's own flow stays as it is. Fields: docs/re/engine.md, Battle mode.
--   GOD=1   the party keeps full HP and full gate energy
--   WEAK=1  every enemy falls to the next hit (HP 1); who the game wants to survive still does
--   WIN=1   L2 and R2 held together win the battle, as the leftover debug code at 8002A56C does with controller 2
local mem = PCSX.getMemPtr()
local function u8(a) return mem[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function p16(a, v) mem[a % 0x200000] = v % 256; mem[(a + 1) % 0x200000] = math.floor(v / 256) end

local CTX = 0x801E0EC0
local BW = CTX - (math.floor((0x6C9C4 + 7) / 8) + 1) * 8
local UNIT, SIZE, UNITS = BW + 0x36E60, 0x3A8, 21  -- the game's own loops: slti v0, i, 0x15; behind them lies other data
local TALK_WINDOW, PAD = BW + 0x5F03C, CTX + 0x100F4  -- the pad's first byte: bit 0 L2, bit 1 R2, 0 while down

L.on_frame(function()
  if u8(CTX + 0x1013C) ~= 2 or u8(CTX + 0x1013D) ~= 1 or u8(BW + 4) ~= 0x1E then return end
  for i = 0, UNITS - 1 do
    local u = UNIT + i * SIZE
    local hp, who = u16(u + 0x1C), u8(u + 0x10)
    if hp ~= 0xFFFF and hp > 0 then
      if who <= 0x10 and GOD then
        p16(u + 0x1C, u16(u + 0x1E))
        if who <= 8 then p16(u + 0x28, 0x140) end  -- on a Gate Robo it empties the technique list
      elseif who >= 0x12 and WEAK and hp > 1 then
        p16(u + 0x1C, 1)
      end
    end
  end
  if WIN and u8(TALK_WINDOW) == 0 and u8(PAD) % 4 == 0 then
    mem[(BW + 4) % 0x200000] = 0x3C
    L.log("WIN by cheat")
  end
end)
