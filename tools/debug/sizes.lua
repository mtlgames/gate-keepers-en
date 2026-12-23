-- For sizes.py: TRAPS = addresses of sprites; logs "SIZE <sprite> <pc>" for each instruction that writes a sprite's width.
local seen = {}
for a in TRAPS:gmatch("%x+") do
  local at = tonumber(a, 16)
  L.on_write(at + 16, at + 17, function()
    local pc = tonumber(PCSX.getRegisters().pc) % 2 ^ 32
    local key = a .. string.format(" %08X", pc)
    if not seen[key] then
      seen[key] = true
      L.log("SIZE " .. key)
    end
  end)
end
