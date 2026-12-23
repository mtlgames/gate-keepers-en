-- How fast a story message types itself out: logs "TYPE frame <n> pair <address>" for each pair of the message that is
-- looked up (call at 80063C04, s1 + 0x94F0). Run with --debugger beside warp.lua, on the original and on a build.
L.on_exec(0x80063C04, function()
  L.log(string.format("TYPE frame %d pair %X", L.frame, tonumber(PCSX.getRegisters().GPR.n.s1) % 2 ^ 32))
end)
