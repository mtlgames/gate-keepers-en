; Messages of the title screen (mode 6) in English. Built by gfx/messages.py: BLOB, TABLE_BIN.
;
; The game draws a message from up to 12 pieces of sheet 0/3, each a quad whose place and corner are written once or by
; code (80072330-800738A0). All twelve messages end at 800738A4. There this code writes the quads of the message again, in
; the buffer that is being filled, from a table of whole English lines; pieces that aren't needed get no width.
; It stands in 80072BFC-8007326B, which only placed the pieces of message 7 in option mode.

.psx
.create BLOB, 0x80072BFC

work    equ s1

; table: 8 bytes an entry: message, piece, u, v, width, y, x (halfword); message 0 ends it
place:
        lbu   t0, 0xF(work)         ; message number, 0 = none
        lw    t1, 0(work)           ; ctx
        beqz  t0, @@out
        lui   t2, 1
        addu  t2, t1, t2
        lbu   t3, 0x11C0(t2)        ; 3 = on the way to option mode, where message 7 speaks of the memory card
        li    t4, 7
        bne   t0, t4, @@plain
        li    t4, 3
        bne   t3, t4, @@plain
        nop
        li    t0, 13
@@plain:
        lw    t1, 0xEC(t1)          ; buffer
        li    t4, 0x758
        mult  t1, t4
        la    t2, table
        mflo  t1
        addu  t1, work, t1
        addiu t1, 0x640             ; first quad of the buffer
@@entry:
        lbu   t3, 0(t2)
        nop
        beqz  t3, @@out
        nop
        bne   t3, t0, @@next
        lbu   t4, 1(t2)             ; piece
        lbu   t5, 2(t2)             ; u
        sll   t6, t4, 2
        addu  t6, t6, t4
        sll   t6, 3                 ; 0x28 bytes a quad
        addu  t6, t1, t6
        lbu   t7, 3(t2)             ; v
        lbu   t4, 4(t2)             ; width
        lbu   t8, 5(t2)             ; y
        lh    t9, 6(t2)             ; x
        sb    t5, 0xC(t6)
        sb    t5, 0x1C(t6)
        addu  t5, t5, t4
        sb    t5, 0x14(t6)
        sb    t5, 0x24(t6)
        sb    t7, 0xD(t6)
        sb    t7, 0x15(t6)
        addiu t7, 20
        sb    t7, 0x1D(t6)
        sb    t7, 0x25(t6)
        sh    t9, 8(t6)
        sh    t9, 0x18(t6)
        sll   t4, 1                 ; a pixel of the sheet is two pixels wide on the screen
        addu  t9, t9, t4
        sh    t9, 0x10(t6)
        sh    t9, 0x20(t6)
        sh    t8, 0xA(t6)
        sh    t8, 0x12(t6)
        addiu t8, 20
        sh    t8, 0x1A(t6)
        sh    t8, 0x22(t6)
@@next:
        b     @@entry
        addiu t2, 8
@@out:
        j     0x800738AC
        addiu s3, zero, 0x110       ; the instruction the jump stands on

        .align 4
table:
        .incbin TABLE_BIN
        .word 0
        .if org() > 0x8007326C
                .error "the messages don't fit into the free block"
        .endif
.close
