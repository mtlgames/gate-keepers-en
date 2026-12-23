; Staff roll: every glyph has its own width. Built by gfx/staff.py: BLOB, BIG, SMALL.
;
; After a glyph the reader moves the pen by the width of its cell (80068DB0). It jumps here instead; the widths are bytes
; at BIG and SMALL (offsets in the layout file 34/0). The code stands in the reader of the narrow glyphs (34/2,
; 80069C4C-80069D43): the English layout has none.

.psx
.create BLOB, 0x80069C4C

roll    equ s4                      ; 0x5C pen, 0x6C kind (0 big, 2 small, 3 the end card), 0x88 layout file
code    equ v1                      ; the glyph's number, from 1

        lw    t0, 0x6C(roll)
        lw    t1, 0x88(roll)
        li    t2, 3
        beq   t0, t2, @@card
        lw    v0, 0x5C(roll)
        beqz  t0, @@table
        addiu t1, BIG - 1
        addiu t1, SMALL - BIG
@@table:
        addu  t1, t1, code
        lbu   t1, 0(t1)
        nop
@@move:
        addu  v0, v0, t1
        j     0x80068DC4
        sw    v0, 0x5C(roll)
@@card:
        b     @@move
        li    t1, 60
.close
