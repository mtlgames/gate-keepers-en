-- Debug warp and string viewer for Gate Keepers (PS1). From a cold boot to any scene by name; no save, no playthrough.
--   emu.py ROM.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='story_05'" --var STOP=1 --frames 9000 --sheet
--   All scenes: tools/debug/scenes.py. All strings: tools/debug/viewer.py. Addresses: docs/re/engine.md.
--
-- How it works: the main loop runs init/loop/end of the mode in ctx+0x1013C, step in ctx+0x1013D. The logos and the
-- title are ended early, and in the one frame where the next mode waits to start, the scene's mode and numbers go in.
-- "SCENE_OK <scene>" is logged once the game itself says the screen is up (its own state bytes, then the scene's keys
-- played) and, with SCENE_FLAG/SCENE_VAL, once that RAM byte holds. With SCENE_FLAG or STOP=1 the run then ends.
--
-- Options (--var NAME=LUA):  SCENE   a name below; without it nothing is warped, only the flag is checked (--sav-cases)
--   LEVEL=60 every member's level | FLAGS='145 14A' story flags (hex) | NAME='<hex sjis>', FAMILY=n player's name
--   AT=0x5A6 story: jump to that script offset; battle: start the talk at that message | VIEW=1 string viewer
--   SNAP=1 the viewer keeps a shot of each box | STRINGS='8001013C ...' the viewer shows these program strings
--   UNLOCK=1 everything seen (option mode, clear save) | GOD=1 the party's HP stays full | STOP=1 end when reached
--   KEYS_AFTER='6 circle;60 -' more keys after the scene's own

local mem = PCSX.getMemPtr()
local function u8(a) return mem[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local function p8(a, v) mem[a % 0x200000] = v end
local function p16(a, v) p8(a, v % 256); p8(a + 1, math.floor(v / 256) % 256) end
local function p32(a, v) p16(a, v % 65536); p16(a + 2, math.floor(v / 65536)) end
-- Turns a game routine into "return". Only before it first runs: the recompiler keeps code it has already seen.
local function ret(a) p32(a, 0x03E00008); p32(a + 4, 0) end

local LOGOS, TITLE, BATTLE, NAMES, OPTION, MENU, FILE, STORY = 0, 1, 2, 3, 5, 6, 7, 8
local CTX = 0x801E0EC0
local MODE, STEP, LOADER = CTX + 0x1013C, CTX + 0x1013D, CTX + 0x1013E
local BATTLE_NO, STORY_NO = CTX + 0x15076, CTX + 0x15078
-- The game's malloc cuts from the top of the free block, so a mode's work area sits right under ctx.
local function work(size) return CTX - (math.floor((size + 7) / 8) + 1) * 8 end
local WORK = { [TITLE] = work(0x588), [BATTLE] = work(0x6C9C4), [NAMES] = work(0x6F94), [OPTION] = work(0xEDD8),
               [MENU] = work(0x1758), [FILE] = work(0x5AB0), [STORY] = work(0x9ED0) }
local BW, MW, SW = WORK[BATTLE], WORK[MENU], WORK[STORY]
local UNIT, UNIT_SIZE = BW + 0x36E60, 0x3A8
local MSG_AT, MSG_LAST, MSG_PTR = BW + 0x61C8C, BW + 0x61C8E, BW + 0x61C90  -- talk: current line, last line, pointers
local ACTION, ACTION_PRM = BW + 0x61F0F, BW + 0x61F10                       -- battle event running, its first number
local TALK_WINDOW, UNIT_WINDOW = BW + 0x5F03C, BW + 0x5CF28                 -- 0 closed, 2 open and waiting

------------------------------------------------------------------------------------------------------------- scenes
-- story/battle = number; title = what the title menu chose (0 new game, 1 load, 3 option); msg = system message
-- keys = "frames button;..." once the scene is up; state = battle state to wait for; unit = "offset=value" (hex) pokes
-- on the hero; gates = the three first units have their gate open; card = write a save first; hold = extra frames;
-- after = the scene is up when this mode starts; ends = the mode its keys must lead to; mash = press circle meanwhile
local SCENES = {}
local DOWN, OK = "6 down;40 -;", "6 circle;60 -;"
local HELP = "6 select;60 -;"

for n = 1, 58 do SCENES[string.format("story_%02d", n)] = { story = n, hold = 120 } end  -- hold: the first line types itself out
for n = 0, 29 do SCENES[string.format("battle_%02d", n)] = { battle = n } end
for n = 1, 28 do SCENES[string.format("card_%02d", n)] = { battle = n, state = 8, hold = 200 } end
SCENES.battle_00.state, SCENES.battle_00.hold = 0x1E, 300  -- a four-minute movie, then talk without a fight
SCENES.battle_29.after = FILE                                -- no fight: it goes on to the save screen
for n = 1, 12 do SCENES[string.format("message_%02d", n)] = { title = 0, msg = n } end

SCENES.title = { stay = true }
SCENES.title_adjust = { stay = true, keys = DOWN .. DOWN .. DOWN .. OK .. "60 -;" }
SCENES.name_entry = { title = 0, hold = 120 }
SCENES.name_confirm = { title = 0, keys = "200 -;6 start;200 -;6 start;100 -;" }  -- surname, given name, prompt
SCENES.save_ask = { save = 1, keys = "400 -;" }
SCENES.save_files = { save = 1, keys = "400 -;6 circle;120 -;" }
local SAVE = "400 -;6 circle;90 -;6 circle;90 -;6 up;40 -;6 circle;400 -;"
SCENES.save_done = { save = 1, keys = SAVE }
local LEAVE = "6 circle;120 -;6 cross;120 -;6 left;40 -;6 circle;120 -;"  -- "resume the game?" starts on No
SCENES.save_next = { save = 1, keys = SAVE .. LEAVE .. "900 -;", ends = STORY }
SCENES.save_no_card = { save = 1, nocard = true, keys = "400 -;" }
SCENES.load_files = { save = 1, card = true, keys = "500 -;" }
SCENES.load_confirm = { save = 1, card = true, keys = "500 -;6 circle;120 -;" }
SCENES.save_overwrite = { save = 1, keys = SAVE .. "6 circle;120 -;6 circle;120 -;" }
SCENES.save_leave = { save = 1, keys = SAVE .. "6 circle;120 -;6 cross;120 -;" }
SCENES.save_delete = { save = 1, keys = SAVE .. "6 circle;120 -;6 square;120 -;" }
SCENES.save_deleted = { save = 1, keys = SCENES.save_delete.keys .. "6 left;40 -;6 circle;300 -;" }
SCENES.load_done = { save = 1, card = true, keys = "500 -;6 circle;120 -;6 up;40 -;6 circle;1100 -;", ends = STORY }

local OPT = "300 -;"
SCENES.option_menu = { title = 3, keys = OPT }
SCENES.option_movies = { title = 3, keys = OPT .. OK .. "120 -;" }
SCENES.option_album = { title = 3, keys = OPT .. DOWN .. OK .. "160 -;" }
SCENES.option_songs = { title = 3, keys = OPT .. DOWN .. DOWN .. OK .. "160 -;" }
SCENES.option_chronicle = { title = 3, keys = OPT .. DOWN .. DOWN .. DOWN .. OK .. "160 -;" }
SCENES.option_movie_play = { title = 3, keys = OPT .. OK .. "120 -;" .. OK .. "900 -;" }
SCENES.option_chronicle_play = { title = 3, keys = OPT .. DOWN .. DOWN .. DOWN .. OK .. "160 -;" .. OK .. "900 -;" }
for n = 0, 8 do  -- album: nine lists, each with its first and last picture
  local list = OPT .. DOWN .. OK .. "160 -;" .. DOWN:rep(n) .. OK .. "200 -;"
  SCENES["album_" .. n] = { title = 3, keys = list }
  SCENES["album_" .. n .. "_first"] = { title = 3, keys = list .. OK .. "200 -;" }
  local bottom = list .. DOWN:rep(16)  -- the list stops at its end: おまけ1, then おまけ2, the character's profile page
  SCENES["album_" .. n .. "_extra"] = { title = 3, keys = bottom .. "6 up;40 -;" .. OK .. "200 -;" }
  SCENES["album_" .. n .. "_last"] = { title = 3, keys = bottom .. OK .. "200 -;" }
end
for n = 0, 7 do  -- songs play from disc 2
  SCENES["song_" .. n] = { title = 3, keys = OPT .. DOWN .. DOWN .. OK .. "160 -;" .. DOWN:rep(n) .. OK .. "900 -;" }
end

local MOVE_MENU, ACT_MENU = OK, OK .. DOWN .. OK
local GATE_LIST = ACT_MENU .. DOWN .. OK
SCENES.battle_unit_menu = { battle = 1, keys = MOVE_MENU }
SCENES.battle_unit_menu_help = { battle = 1, keys = MOVE_MENU .. HELP }
SCENES.battle_action_menu = { battle = 1, keys = ACT_MENU }
SCENES.battle_action_help = { battle = 1, keys = ACT_MENU .. HELP }
SCENES.battle_gate_open = { battle = 1, keys = GATE_LIST }
SCENES.battle_gate_open_help = { battle = 1, keys = GATE_LIST .. HELP }
SCENES.battle_turn_menu = { battle = 1, keys = "6 start;80 -;" }
SCENES.battle_turn_help = { battle = 1, keys = "6 start;80 -;" .. HELP }
SCENES.battle_objective = { battle = 1, keys = "6 start;80 -;6 circle;160 -;" }
SCENES.battle_members = { battle = 1, keys = "6 start;80 -;" .. DOWN .. "6 circle;160 -;" }
SCENES.battle_phase_end = { battle = 1, keys = "6 start;80 -;6 up;40 -;6 circle;100 -;" }
SCENES.battle_enemy_phase = { battle = 1, keys = "6 start;80 -;6 up;40 -;6 circle;100 -;6 left;40 -;6 circle;90 -;" }
SCENES.battle_items = { battle = 14, unit = "13=8D", keys = OK .. DOWN .. DOWN .. OK .. "40 -;" }
SCENES.battle_items_help = { battle = 14, unit = "13=8D", keys = OK .. DOWN .. DOWN .. OK .. "40 -;" .. HELP }
SCENES.battle_technique = { battle = 1, unit = "28=40 29=1", level = 60, keys = GATE_LIST .. "6 up;60 -;6 circle;80 -;6 circle;200 -;" }
SCENES.battle_robo_help = { battle = 14, gates = true, keys = GATE_LIST .. "6 up;60 -;" .. HELP }
SCENES.battle_robo_partner = { battle = 14, gates = true, keys = GATE_LIST .. "6 up;60 -;6 circle;100 -;" }
SCENES.battle_robo = { battle = 14, gates = true, keys = GATE_LIST .. "6 up;60 -;6 circle;100 -;6 circle;100 -;6 circle;700 -;" }
SCENES.battle_robo_return = { battle = 14, gates = true, god = true, keys = SCENES.battle_robo.keys
  .. "6 cross;60 -;6 start;80 -;6 up;40 -;6 circle;100 -;6 left;40 -;6 circle;2400 -;" .. GATE_LIST .. "6 up;60 -;" .. HELP }
SCENES.battle_sortie = { battle = 14, state = 201, hold = 100 }
SCENES.battle_start = { battle = 1, state = 11, hold = 60 }
SCENES.battle_won = { battle = 1, win = true, state = 61, hold = 40 }
SCENES.battle_lost = { battle = 1, lose = true, state = 61, hold = 40 }
SCENES.battle_27_won = { battle = 27, win = true, after = STORY, hold = 900 }
-- Techniques, their help and the status pages of the 9 members (0-8) and the Gate Robos (9, B-10; A is empty)
for _, id in ipairs { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 14, 15, 16 } do
  local unit = string.format("28=40 29=1 10=%X", id)  -- 28: gate energy, differs per battle; at 0 ゲート技 is greyed out
  for row = 0, id == 12 and 2 or id == 13 and 3 or 5 do
    SCENES[string.format("gate_%02d_%d", id, row + 1)] = { battle = 1, level = 60, unit = unit, keys = GATE_LIST .. DOWN:rep(row) .. HELP }
  end
  if id < 9 then
    SCENES[string.format("status_%02d", id)] = { battle = 1, level = 60, unit = unit, keys = OK .. "6 up;40 -;6 circle;120 -;" }
    SCENES[string.format("status_%02d_2", id)] = { battle = 1, level = 60, unit = unit, keys = OK .. "6 up;40 -;6 circle;120 -;6 down;100 -;" }
  end
end
SCENES.battle_robo_status = { battle = 14, gates = true, keys = SCENES.battle_robo.keys .. "6 up;40 -;6 circle;120 -;" }
SCENES.battle_robo_status_2 = { battle = 14, gates = true, keys = SCENES.battle_robo_status.keys .. "6 down;100 -;" }

-- The ending: script 29 from its narration on, one partner flag each (0x145-0x14C), and none; then the staff roll
for n = 0, 7 do
  SCENES["epilogue_" .. n] = { story = 29, at = 0xAB8, flags = string.format("%X", 0x145 + n), hold = 2400, mash = true }
end
-- Movies: number = { story, offset of its 9D command }. 0 is option_movie_play, 1 opens battle_00, 18-24 (and 17) are
-- the partner endings, white for their first 15 seconds. Without STOP the movie plays to its end.
for id, at in pairs {
  [2] = { 1, 0x83A }, [3] = { 3, 0x3562 }, [4] = { 5, 0x4156 }, [5] = { 6, 0x42F1 }, [6] = { 12, 0x71 }, [7] = { 12, 0xF67 },
  [8] = { 17, 0x5B71 }, [9] = { 20, 0x1165 }, [10] = { 22, 0x5534 }, [11] = { 25, 0x16E6 }, [12] = { 25, 0x1EA2 },
  [13] = { 25, 0x20DB }, [14] = { 28, 0x8 }, [15] = { 28, 0x399 }, [16] = { 29, 0x665 }, [17] = { 29, 0xA9A },
  [18] = { 29, 0xA90 }, [19] = { 29, 0xA9F }, [20] = { 29, 0xAA4 }, [21] = { 29, 0xAA9 }, [22] = { 29, 0xA95 },
  [23] = { 29, 0xAAE }, [24] = { 29, 0xAB3 },
} do
  SCENES[string.format("movie_%02d", id)] = { story = at[1], at = at[2], hold = id > 16 and 1800 or 900 }
end
SCENES.epilogue_alone = { story = 29, at = 0xAB8, hold = 1500, mash = true }
SCENES.staff_roll = { story = 29, at = 0xC8B, hold = 1500, mash = true }
SCENES.staff_roll_end = { story = 29, at = 0xC8B, after = FILE, mash = true }

local scene = SCENE and SCENE ~= "" and (SCENES[SCENE] or error("warp.lua: no scene " .. tostring(SCENE)))
if scene then
  scene.at, scene.flags, scene.level = AT or scene.at, FLAGS or scene.flags, LEVEL or scene.level
  if scene.battle and scene.story then error("a scene is a story or a battle") end
end

------------------------------------------------------------------------------------------------------------- helpers
local function keys(s) for n, b in s:gmatch("(%d+) ([^;]+)") do L.press(b, tonumber(n)) end end

local since, held = -1, 0           -- mode and step now, frames in them with the file loader idle
local bstate, bheld = -1, 0         -- battle state, frames in it
local warped, stage = not scene, 0  -- stage 2: keys queued
local up_at, reached, ids, shown    -- frame the scene came up; SCENE_OK state; the viewer's strings
local quiet = 0                     -- frames the player has had control
local moved, left = false, false    -- the script's PC was set to scene.at; the script went on from there
local saving = false                -- the keys that write the save are queued

local still_pc, still_since = -1, 0
local function story_pc()
  -- Base and PC (offset) once the first box waits for a button: the scene is set up, and the next op is read from the PC
  local base = u32(SW + 0x128)
  local pc = u32(SW + 0x12C) - base
  if base < 0x80010000 or base >= SW or pc <= 0 or pc > 0x10000 or u8(LOADER) == 1 then return end
  local op = u8(SW + 0x9BD4)
  if pc ~= still_pc then still_pc, still_since = pc, L.frame end  -- a box holds it; while a file loads it is leftovers
  if (op == 0xB1 or op == 0xB4) and u8(base + pc - 1) == 0 and L.frame - still_since >= 8 then return base, pc end
end

local function prepare()
  -- What every scene needs in the game data, then the scene's own numbers
  for i = 0, 8 do
    local char = CTX + 0x11088 + 4 * i
    if scene.level then p8(char, scene.level - 1) end
    p16(char + 2, 100)  -- affection 0 means "has not joined": with nobody to pick, the sortie screen never ends
  end
  for f in (scene.flags or ""):gmatch("%x+") do
    f = tonumber(f, 16)
    local a = CTX + 0x110AE + math.floor(f / 8)
    p8(a, bit.bor(u8(a), bit.lshift(1, f % 8)))
  end
  if NAME then
    local i = 0
    for b in (NAME .. "7C7C"):gmatch("%x%x") do p8(CTX + 0x11074 + i, tonumber(b, 16)); i = i + 1 end
    p16(CTX + 0x11084, FAMILY or 2)
  end
  if UNLOCK or scene.title == 3 then  -- battles cleared, endings, movies and pictures seen; 66/67 are the screen position
    for a = 0x11060, 0x11073 do if a ~= 0x11066 and a ~= 0x11067 then p8(CTX + a, 0xFF) end end
    p8(CTX + 0x11063, 0x3F); p8(CTX + 0x11064, 1)
  end
end

local function warp()
  prepare()
  if scene.battle then p16(BATTLE_NO, scene.battle); p8(MODE, BATTLE)
  elseif scene.save then  -- the save screen after that battle: the next story is one higher, as the battle's end sets it
    p8(CTX + 0x111C0, 2); p8(CTX + 0x111C1, scene.save); p8(CTX + 0x11086, 1); p8(CTX + 0x11087, scene.save + 1)
    p16(BATTLE_NO, scene.save); p16(STORY_NO, scene.save + 1); p8(MODE, FILE)
  elseif scene.title then
    p8(CTX + 0x111C0, scene.title)  -- mode 6 checks card and disc, then opens the screen
    if scene.title ~= 1 or scene.msg then ret(0x800744E0); ret(0x80074A0C) end  -- without its card routines
  elseif scene.story then p16(STORY_NO, scene.story); p8(MODE, STORY) end
end

------------------------------------------------------------------------------------------------------- string viewer
-- Story: the loaded script is replaced by its messages and choices, one after the other, with speaker and portrait.
-- Battle: the first talk's last line is raised to the end of the table. Each box is logged as "TEXT <hex>":
-- 1FFOOOO = story file FF, offset OOOO; 2BB0III = battle BB, line III; else a program address. AT shows one id only.
local SIZE = { [0x00] = 0, [0x81] = 0, [0xFE] = 0, [0xA4] = 3, [0x80] = 4 }
for _, op in ipairs { 0x82, 0x83, 0x9D, 0x9E, 0xA0, 0xA1, 0xA5, 0xAA, 0xAB, 0xAD, 0xB2, 0xB5, 0xB6, 0xB8, 0xBE, 0xBF, 0xC0, 0xC1, 0xC2 } do SIZE[op] = 1 end
for _, op in ipairs { 0x84, 0x85, 0x93, 0x97, 0x99, 0x9B, 0x9C, 0x9F, 0xA3, 0xA9, 0xB3, 0xBB } do SIZE[op] = 2 end

local function op_end(p)
  local op = u8(p)
  if op == 0xB1 or op == 0xB4 then
    p = p + 1
    while u8(p) ~= 0 do p = p + 1 end
    return p + 1
  end
  if op == 0x86 then return p + (u8(p + 1) == 2 and 6 or 8) end
  if op == 0xBC then return p + 1 + u8(p + 1) end
  if op == 0xB7 then return p + 2 + u8(p + 1) end
  return SIZE[op] and p + 1 + SIZE[op]
end

-- STRINGS = "8001013C ...": program strings instead, three lines to a box ("__" is their line break, "||" their end)
local function program_strings(out)
  for a in STRINGS:gmatch("%x+") do
    a = tonumber(a, 16)
    local p, lines = a, 0
    ids[#out] = a
    out[#out + 1] = 0xB1
    while u8(p) ~= 0 and not (u8(p) == 0x7C and u8(p + 1) == 0x7C) do
      if u8(p) == 0x5F and u8(p + 1) == 0x5F then
        lines, p = lines + 1, p + 2
        if lines % 3 == 0 then out[#out + 1] = 0; out[#out + 1] = 0xB1
        else out[#out + 1] = 0xB1; out[#out + 1] = 0xB1 end
      else
        if u8(p) > 0x80 and (u8(p) < 0xA0 or u8(p) > 0xDF) then out[#out + 1] = u8(p); p = p + 1 end  -- two-byte
        out[#out + 1] = u8(p); p = p + 1
      end
    end
    out[#out + 1] = 0
  end
end

local function only_messages(base)
  local out, p = {}, base
  ids = {}
  if STRINGS then program_strings(out) end
  local face = {}  -- op -> where it last stood: 9E speaker, 9F portrait, A0 expression
  while not STRINGS and u8(p) ~= 0xFF and not (AT and p - base > AT) do
    local op, e = u8(p), op_end(p)
    if not e then L.log("viewer: no size for op " .. op .. " at " .. (p - base)) break end
    if op == 0x9E or op == 0x9F or op == 0xA0 then face[op] = p end
    if (op == 0xB1 or op == 0xB4) and (not AT or p - base == AT) then
      for _, f in ipairs { 0x9F, 0xA0, 0x9E } do
        if face[f] then for a = face[f], op_end(face[f]) - 1 do out[#out + 1] = u8(a) end end
      end
      face = {}
      ids[#out] = p - base
      for a = p, e - 1 do out[#out + 1] = u8(a) end
      if op == 0xB4 and u8(e) == 0x86 then  -- the answer branch belongs to the choice box: every answer goes on
        local to = #out + op_end(e) - e
        out[#out + 1] = 0x86; out[#out + 1] = u8(e + 1)
        while #out < to do out[#out + 1] = to % 256; out[#out + 1] = math.floor(to / 256) end
      end
    end
    p = e
  end
  ids.last = #out
  out[#out + 1] = 0xFF; out[#out + 1] = 0xFF
  for i, v in ipairs(out) do p8(base + i - 1, v) end
end

local waiting, last_pc = 0, -1
local function view_story()
  if not ids then
    local base = story_pc()
    if base then only_messages(base); p32(SW + 0x12C, base) end
    return
  end
  local base = u32(SW + 0x128)
  local pc = u32(SW + 0x12C) - base
  local at
  for a in pairs(ids) do if type(a) == "number" and a < pc and (not at or a > at) then at = a end end
  local after = at and op_end(base + at)  -- a choice box waits behind its answer branch
  if at and at ~= shown and (pc == after - base or u8(base + at) == 0xB4 and pc == op_end(after) - base) then
    shown = at
    L.log(STRINGS and string.format("TEXT %08X", ids[at]) or string.format("TEXT 1%02X%04X", u16(STORY_NO) - 1, ids[at]))
  end
  waiting = pc == last_pc and waiting + 1 or 0  -- 80 frames: the longest message has typed itself out
  if DEBUG and pc ~= last_pc then L.log(string.format("f%d pc %04X op %02X", L.frame, pc, u8(SW + 0x9BD4))) end
  last_pc = pc
  if waiting == 80 and SNAP and at then L.shot(string.format("t_1%02X%04X_%04X.png", u16(STORY_NO) - 1, ids[at] % 0x10000, pc)) end
  if waiting >= (SNAP and 82 or 2) and waiting % 16 == 2 then L.press("circle", 4) end
  if waiting > 400 then
    L.log(pc >= ids.last and "viewer: end" or "viewer: stuck at " .. pc)
    L.stop()
  end
end

local function on_map(id)
  for i = 0, 19 do
    local unit = UNIT + i * UNIT_SIZE
    if u8(unit + 0x10) == id and u16(unit + 0x1C) ~= 0xFFFF then return true end
  end
end

local function talking() local a = u8(ACTION) return a >= 1 and a <= 3 end  -- these show lines up to ACTION_PRM

local function view_battle()
  local at, last = u8(MSG_AT), AT or u8(MSG_LAST)
  if not ids then  -- the game skips lines whose speaker is not on the map: give them to the hero
    ids = {}
    last = u8(MSG_LAST) + 1  -- the changed objective stands one behind the last talk line
    p8(MSG_LAST, last)
    at = AT or 0             -- battle 29 opens on line 69
    p8(MSG_AT, at)
    for i = 0, last do
      local slot = u32(MSG_PTR + 4 * i)
      if slot ~= 0 and u8(slot + 1) > 0 and u8(slot + 1) < 9 and not on_map(u8(slot + 1)) then p8(slot + 1, 0) end
    end
  end
  if talking() then p16(ACTION_PRM, last + 1) end
  if at <= last and at ~= shown and u8(TALK_WINDOW) == 2 then
    shown = at
    local id = string.format("2%02X0%03X", u16(BATTLE_NO), at)
    L.log("TEXT " .. id)
    if SNAP then L.shot("t_" .. id .. ".png") end
  end
  if at > last or (at == last and shown == last) then
    L.log("viewer: end")  -- at once: behind the last line there is nothing to show
    L.stop()
  end
end

-------------------------------------------------------------------------------------------------------------- battle
local function battle(n)
  if u32(BW) ~= CTX then return end
  if u8(BW + 4) ~= bstate then bstate, bheld = u8(BW + 4), 0 end
  bheld = bheld + 1
  if bstate == 201 and scene.state ~= 201 and bheld > 60 then  -- pick the two units to send out
    if bheld % 120 == 0 then L.press("circle", 10) elseif bheld % 120 == 60 then L.press("right", 10) end
  end
  if bstate ~= 0x1E then return end
  if (scene.win or scene.lose) and bheld == 60 then
    if scene.lose then p16(UNIT + 0x1C, 0) end
    p8(BW + 4, 0x3C)
  end
  if GOD or scene.god then
    for i = 0, 2 do local u = UNIT + i * UNIT_SIZE; if u16(u + 0x1C) ~= 0xFFFF then p16(u + 0x1C, u16(u + 0x1E)) end end
  end
  if VIEW then view_battle() end
  if (VIEW or stage < 2) and u8(TALK_WINDOW) == 2 and n % 16 == 0 then L.press("circle", 4) end
  if VIEW or stage == 2 then return end
  if talking() then p16(ACTION_PRM, scene.at and math.max(scene.at, 0) or 0) end  -- one line instead of the whole talk
  quiet = u8(UNIT_WINDOW) == 2 and u8(TALK_WINDOW) == 0 and quiet + 1 or 0          -- the player has control
  if quiet == 30 then
    for i = 0, scene.gates and 2 or -1 do p16(UNIT + i * UNIT_SIZE + 0x28, 0x140) end
    for o, v in (scene.unit or ""):gmatch("(%x+)=(%x+)") do p8(UNIT + tonumber(o, 16), tonumber(v, 16)) end
  end
end

-- Is the scene's screen up? (its keys come after this)
local function is_up(mode, step)
  if scene.after then return mode == scene.after and held > 5 end
  if scene.stay then return mode == TITLE and step == 1 and held > 200 end
  if scene.battle then
    if mode ~= BATTLE or step ~= 1 or u32(BW) ~= CTX then return false end
    if scene.state then return bstate == scene.state end
    return quiet >= 60
  end
  if scene.msg then return mode == MENU and step == 1 and u32(MW) == CTX and u8(MW + 0xF) == scene.msg and held > 160 end
  if scene.title then return mode == (scene.title == 3 and OPTION or NAMES) and step == 1 and u32(WORK[mode]) == CTX end
  if scene.save then return mode == FILE and step == 1 and u32(WORK[FILE]) == CTX and (not scene.card or stage == 1) end
  return mode == STORY and (up_at or story_pc()) and true
end

L.on_frame(function(n)
  if n < 300 then return end
  local mode, step = u8(MODE), u8(STEP)
  if mode * 10 + step ~= since then
    since, held = mode * 10 + step, 0
    L.log("f" .. n .. " mode " .. mode .. " step " .. step .. " battle " .. u16(BATTLE_NO) .. " story " .. u16(STORY_NO))
  end
  -- the file loader must be idle, or the next load returns nothing and the screens stay empty
  held = u8(LOADER) == 0 and held + 1 or 0

  if not scene then  -- --sav-cases: only the flag
  elseif not warped then
    if step == 0 and mode == TITLE then p16(CTX + 4, 0) end  -- main makes it 1: the title menu without the movie
    if step == 1 and mode == LOGOS and held == 30 then p8(STEP, 2) end
    if scene.stay then warped = mode == TITLE and step == 1
    elseif step == 1 and mode == TITLE and held == 30 then p8(STEP, 2) end
    if step == 0 and mode == MENU then warp(); warped = true end
    if warped then L.log("WARP " .. SCENE .. " frame " .. n) end
  else
    if mode == MENU and step == 1 and u32(MW) == CTX and scene.title then
      if scene.msg then
        p8(MW + 0xF, scene.msg)
        if u8(MW + 0xC) > 4 then p8(MW + 0xC, 4) end
      elseif u8(MW + 0xC) == 4 then p8(MW + 0xD, 1); p8(MW + 0xC, 5) end  -- answered: go on to the chosen screen
    end
    if mode == BATTLE and step == 1 then battle(n) end
    if VIEW and mode == STORY then view_story() end
    if mode == STORY and scene.at and not moved and not VIEW and story_pc() then
      moved = true
      p32(SW + 0x12C, u32(SW + 0x128) + scene.at)
    end
    if moved and not left then  -- the open box needs a press; none after it, that would skip a movie
      if mode == STORY and u32(SW + 0x12C) == u32(SW + 0x128) + scene.at then
        if n % 20 == 0 then L.press("circle", 4) end
        return
      end
      left = true
      if not scene.after then up_at = n end
    end
    if scene.card and stage == 0 and mode == FILE and step == 1 and not saving then
      saving = true
      keys(SAVE .. LEAVE)  -- let the game write a save, then open the load screen
    end
    if scene.card and stage == 0 and mode ~= FILE and mode ~= MENU and step == 0 then
      p8(CTX + 0x111C0, 1); p8(MODE, FILE); stage = 1
      return
    end
    if not up_at and (not scene.at or left or scene.battle) and is_up(mode, step) then
      up_at = n
      if scene.keys then keys(scene.keys) end
      if KEYS_AFTER then keys(KEYS_AFTER) end
      if stage ~= 1 then stage = 2 end
    end
    if (up_at or moved) and scene.mash and n % 30 == 0 then L.press("circle", 6) end
  end

  -- proof
  local ok = warped and (not scene or up_at and n - up_at >= (scene.hold or 20) and (scene.mash or L.route_done()))
  if ok and scene and scene.ends then ok = mode == scene.ends end
  if ok and SCENE_FLAG then ok = u8(SCENE_FLAG) == SCENE_VAL end
  if ok ~= reached and (SCENE_FLAG or ok) then
    reached = ok
    L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
    if ok and scene then
      local w = WORK[mode] or CTX
      local t = {}
      for i = 4, 23 do t[#t + 1] = string.format("%02X", u8(w + i)) end
      L.log(string.format("STATE mode %d work %08X +4: %s", mode, w, table.concat(t, " ")))
      if DUMP then L.dump_ram("ram.bin") end
      if (SCENE_FLAG or STOP) and not VIEW then L.stop() end
    end
  end
end)
