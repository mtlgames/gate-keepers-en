; English text engine for Gate Keepers (PS1). Built by tools/engine.py; design and formats: docs/re/font-engine.md.
;
; The game turns every two bytes of text into one 12x11 glyph with 80019A7C(ctx, code) and draws it as a sprite. Here
; that lookup reads ASCII: it draws proportional letters into a line of pixels, cuts the line into cells of 12 pixels,
; and gives each caller the next cell of its string. Callers, sprites and buffers stay as they are.
;
; armips doesn't insert load-delay nops: check every load by hand, also into jump targets.

.psx

; ---- from tools/engine.py: the paths PROGRAM, PROGRAM_OUT, BIN_OUT, LETTERS_BIN, PAIRS_BIN, LONG_BIN, MOVED_BIN, NAME_BIN; PAYLOAD_AT,
; NAME_PAIRS ----

CTX_MODE     equ (0x1013C)      ; game mode, from ctx
CTX_TABLE    equ (0x10140)      ; 1,932 character codes, from ctx
LoadImage    equ 0x8009EEA0

SLOT_COUNT        equ (672)          ; glyph cells drawn at run time: 168 places of 12x11 pixels, four bit planes each
PLACES       equ (168)
FIRST_ROW    equ (15)           ; font rows 15-22
PER_ROW      equ (21)
KEEP         equ (450)          ; a cell looked up within the last KEEP lookups is not replaced
KEEP_TEXT    equ (200)          ; ... when labels take so much room that none is older: more than any page of text has
NONE         equ (0x3FF)
USED         equ (0x4000)
PINNED       equ (0x8000)

ST_NEXT      equ 0              ; address of the pair the caller will ask for next
ST_SRC       equ 4              ; next byte to draw
ST_SUB       equ 8              ; inside an expansion (letter pair, number): its next byte, else 0
ST_PEN       equ 12             ; pixels drawn past the start of the current cell
ST_ENDED     equ 16
ST_END       equ 20             ; where the text ended: a caller that comes this far reads another string
ST_ROWS      equ 24             ; 11 words: the pixels from the start of the current cell, bit 0 on the left
ST_SIZE      equ (72)
LINE_COUNT       equ (4)

F_PIN        equ (1)            ; a label: looked up once and then shown while any number of texts pass; kept until the mode changes
F_SINGLE     equ (4)            ; every pair is one letter of its own
F_LEFT       equ (8)            ; starts at the left: 06 nn moves nothing
F_NUMBER     equ (2)           ; w0-w7 = battle counters, s2 = battle work area

R_S0 equ 0x10
R_S1 equ 0x14
R_S2 equ 0x18
R_S3 equ 0x1C
R_S4 equ 0x20
R_FP equ 0x30
R_V0 equ 0x34

; Memory from the old start of the heap: these buffers (cleared by init), then the payload, then the heap.
sequence     equ 0x800EB180
hand         equ (sequence + 2)
next_state   equ (sequence + 4)
states       equ (sequence + 8)
buckets      equ (states + LINE_COUNT * ST_SIZE)
slots        equ (buckets + 256)
pixels       equ (slots + SLOT_COUNT * 8)
PAYLOAD      equ (pixels + PLACES * 68)

.macro site,address,register,offset,flags
	.word address, offset
	.byte register, flags, 0, 0
.endmacro

; ==================================================================== program

.open PROGRAM, PROGRAM_OUT, 0x8000F800

; The heap starts behind the payload; its end (0x801F6000) stays.
.org 0x80019774
	lui	a0, PAYLOAD_END >> 16
	ori	a0, a0, PAYLOAD_END & 0xFFFF
	lui	a1, (0x801F6000 - PAYLOAD_END) >> 16
	jal	0x8009C518
	ori	a1, a1, (0x801F6000 - PAYLOAD_END) & 0xFFFF

.org 0x80019A7C
	j	lookup
	nop

; File 0/2 used to be the character table, copied here with a loop. Now it starts with the payload. s2 = ctx, s3 = file.
.org 0x800194F0
	li	t0, PAYLOAD
	move	t1, s3
	li	t2, PAYLOAD_END
@@copy:
	lw	t3, 0(t1)
	addiu	t1, t1, 4
	sw	t3, 0(t0)
	addiu	t0, t0, 4
	bne	t0, t2, @@copy
	nop
	li	t2, 0xA0		; BIOS FlushCache: the copied words are code
	jalr	t2
	li	t1, 0x44
	move	a0, s2
	jal	init
	addiu	a1, s3, PAYLOAD_END - PAYLOAD
	b	0x80019570
	nop
.if org() > 0x80019570
	.error "boot code too long"
.endif

; Technique names: hand over the address instead of the code.
.org 0x800373EC
	nop
.org 0x800373F4
	jal	lookup_technique

; Battle talk: a counter (w0-w7) is part of the line now, not a row of digits with cells of its own.
.org 0x8003942C
	j	0x80039670
	nop

; Text sprites were 11 pixels wide in cells of 12; letters run across the cells and need all 12. The code always wrote
; one register, 11, as height and width. Now the register holds height | width << 16, and `swl` at width + 1 stores its
; upper half. The constant stands in the place of a gate name (all of those have moved), next to $gp.
SIZE_AT equ 0x800CD4E0
GP_VALUE equ 0x800CD4C4
.org SIZE_AT
	.word	0x000C000B
.macro size,address,register
	.org address
	lw	register, SIZE_AT - GP_VALUE(gp)
.endmacro
.macro wide,address,register,offset,base
	.org address
	swl	register, offset + 1(base)
.endmacro
	size 0x8003DAC0, t6
	wide 0x8003DBC8, t6, 0x2B94, v0		; menus
	wide 0x8003DD7C, t6, 0x4D80, v0		; row of 8 cells
	wide 0x8003DE84, t6, 0x727C, v1		; talk: speaker
	wide 0x8003DEF4, t6, 0x736C, v0		; talk: text
	wide 0x8003E0B0, t6, 0x4FD8, v0		; name over a window
	wide 0x8003E274, t6, 0x5AE4, a1		; unit window
	wide 0x8003E674, t6, 0x7DB8, s0		; turn menu
	wide 0x8003E7A0, t6, 0x0214, s0		; end of phase
	wide 0x8003E8B4, t6, 0x07E8, v1		; help
	wide 0x8003E910, t6, 0x0E28, v0
	size 0x8004511C, t4			; swapped with the instruction behind it: a load needs a gap
	addiu	a1, a1, 1
	wide 0x80045128, t4, 0x00C8, v0		; sortie: names
	size 0x800455DC, t0
	wide 0x8004568C, t0, 0x1120, a0		; sortie: prompt
	size 0x80066690, t2
	wide 0x800666C0, t2, 0x0C, v1		; story: message
	size 0x80066708, t3
	wide 0x8006673C, t3, 0x0C, v1
	size 0x80066898, fp
	wide 0x80066914, fp, 3, s2		; story: talk / move
	wide 0x800669C4, fp, 3, s2
	size 0x80066BC4, s3
	wide 0x80066C64, s3, 6, s0		; story: date

; Status page. Its 65 cells were 12 (squad, rank), 7 (birthday), 9 (gate); now 10, 7, 11.
; Rank: four cells from cell 6 instead of one. Gate: 11 cells from cell 17 instead of two from cell 19.
.org 0x80036CEC				; v0 = member, 0 = the leader; s3, s4 = the two ranks
	blez	v0, @@leader
	sw	v0, 0x68(sp)
	b	@@rank
	move	a1, s4
@@leader:
	move	a1, s3
@@rank:
	move	a0, s2
	li	a2, 6
	jal	draw_cells
	li	a3, 4
	li	s0, 17
	li	s1, 17 * 20
	lui	s3, 5
	ori	s3, s3, 0x8000
	b	0x80036DEC
	lui	s4, 1
.org 0x80036E0C
	lhu	a1, -17 * 2(v0)
.org 0x80036EE8
	slti	v0, s0, 28
.org 0x80036664				; which cells stand in which row
	slti	v0, s0, 10
.org 0x80036670
	slti	v0, s0, 17
.org 0x800366C4
	slti	v0, s0, 17
.org 0x80013AB8 + 10 * 4		; where a cell starts a new column (0x8003E374: 12 pixels behind the last one)
	.word	0x8003E2F4, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E344, 0x8003E2F4
	.word	0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374, 0x8003E374
; Birthday: cells 10-15; cell 16 stands behind the age.
.org 0x80037584
	lw	a1, 0x68(sp)
	jal	status_date
	move	a0, s2
	b	0x800376D8
	nop
; The rest of that loop's place: the default name and the code that copies it (a new game starts before the payload is
; sure to be there). NAME_BIN has 16 bytes. s0 = ctx + 0x10000, v1 = address of the name.
default_name:
	.incbin NAME_BIN
copy_default_name:
	la	t3, default_name
	lw	t8, 0(t3)
	lw	t9, 4(t3)
	lw	t2, 8(t3)
	lw	t4, 12(t3)
	sw	t8, 0x1074(s0)
	sw	t9, 0x1078(s0)
	sw	t2, 0x107C(s0)
	sw	t4, 0x1080(s0)
	addiu	v0, zero, NAME_PAIRS
	sh	v0, 0x1084(s0)
	li	v0, 2
	sb	v0, 0x5036(s0)
	jr	ra
	sw	v1, 0x1994(s0)
.org 0x80018F04
	jal	copy_default_name
	nop
	b	0x80018F30
	nop
; Battle scripts, `$$`: the surname is the second part of the name now. v1 = ctx, t2 = 0x10000, t1 = pairs written.
.org 0x80030208
	addu	v0, v1, t2
	lhu	a0, 0x1084(v0)
	sll	v0, t1, 1
	addu	a2, v0, t4
	sll	v0, a0, 1
	addu	v1, v1, v0
	addu	v1, v1, t2
@@surname:
	lhu	v0, 0x1074(v1)
	ori	at, zero, 0x7C7C
	beq	v0, at, 0x80030284
	addiu	v1, v1, 2
	lw	a0, 0x35E0(t0)
	addiu	a3, a3, 2
	addu	a0, a0, a2
	sh	v0, 0x138(a0)
	addiu	t1, t1, 1
	b	@@surname
	addiu	a2, a2, 2
; Story messages: B2 B2 = first part of the name (the given name now), B3 B3 = the rest up to `||` (the surname).
; The game copied 16 bytes less the first part, end mark and all. a0 = text, s0 = buffer (all 0).
.org 0x80063AA4
	lw	t8, 0x6428(sp)		; ctx
	lui	t9, 1
	addu	t8, t8, t9
@@next:
	lbu	v1, 0(a0)
	lbu	t2, 1(a0)
	beqz	v1, 0x80063BA8
	addiu	a0, a0, 1
	bne	v1, t2, @@plain
	addiu	t1, v1, -0xB2
	sltiu	t3, t1, 2
	beqz	t3, @@plain
	nop
	addiu	a0, a0, 1
	lhu	t4, 0x1084(t8)
	addiu	t5, t8, 0x1074
	sll	t4, t4, 1
	beqz	t1, @@copy
	addu	t6, t5, t4
	move	t5, t6
	addiu	t6, t8, 0x1084
@@copy:
	beq	t5, t6, @@next
	li	t9, 0x7C7C
	lhu	t7, 0(t5)
	addiu	t5, t5, 2
	beq	t7, t9, @@next
	nop
	sh	t7, 0(s0)
	b	@@copy
	addiu	s0, s0, 2
@@plain:
	sb	v1, 0(s0)
	b	@@next
	addiu	s0, s0, 1
.if org() > 0x80063BA8
	.error "story names too long"
.endif
; Choice of members: with room for only one the game drew the digit 1 over the 2 of its prompt. English has a second
; prompt instead, in the place of that digit's code. s3 = work area, s6 = which prompt, s0 = its text.
.org 0x80047268
	j	sortie_prompt
	sll	v1, s6, 2
	nop
sortie_loop:
.org 0x800472F4
	b	0x80047388
	nop
sortie_prompt:
	lbu	v0, 9(s3)
	addu	v1, sp, v1
	sltiu	v0, v0, 3
	beqz	v0, @@two
	nop
	bnez	s6, @@two
	la	s0, one_prompt
	j	sortie_loop
	nop
@@two:
	lw	s0, 0x10(v1)
	j	sortie_loop
	nop
.if org() > 0x80047388
	.error "sortie prompt too long"
.endif

; Name screen: five letters for the given name, whatever the surname has (the game allows six for both), and two pages of
; letters, A-Z and a-z: the third repeats the first, the fourth was the index of the kanji and types nothing.
.org 0x8006AC70
	li	v0, 5
.org 0x8006CF04
	slti	v0, v0, 2
.org 0x8006D078
	nop
.org 0x8006D09C
	li	v0, 5
.org 0x8006F644
	li	v0, 5
.org 0x8006FAA8
	li	v0, 5
.org 0x8007031C
	slti	v0, v0, 2
.org 0x80070388
	li	v0, 1
; Name screen: the confirmed name.
.org 0x8006F778
	jal	store_name
	move	a0, s1
	b	0x8006F8D4
	nop

; Story: the date is text in the five cells that held the signs for era, year, month and day.
.org 0x80066B40
	li	v0, 0				; width of the digits
.org 0x80066C08
	move	v0, zero			; the cells stay empty until story_date fills them
.org 0x80066C80
	addiu	s1, s1, 12			; x of the next cell
.org 0x80066C9C
	addiu	s1, s1, 12
.org 0x800612F0
	jal	story_date
; The speaker's name was filled up with full-width spaces, whose first byte is a letter here.
.org 0x8005F9B4
	li	a0, 0x0101

; Songs of option mode: the white that follows the singing. A line has parts with x, width, first and last moment (20/2,
; gfx/option.py scales them to the English). The game moved the white at a fixed speed for each song, too slow for longer
; lines; now it reaches the end of a part at the part's last moment. a0 = work area, a1 = now.
.org 0x80091998
	lbu	t0, 0x3CC1(a0)		; the line on the screen + 2
	ori	t1, zero, 0x8000
	addu	t1, a0, t1
	lb	t3, 0x2BF4(a0)		; song
	lb	t2, 0x11F9(t1)		; part
	sll	t4, t3, 1
	addu	t4, t4, t3
	sll	t4, t4, 3
	addu	t4, t4, t3
	sll	t4, t4, 3
	addu	t4, a0, t4		; + 200 * song
	sll	t5, t2, 2
	addu	t5, t4, t5
	lw	t6, 0x958(t5)		; last moment
	li	t7, -1
	beq	t6, t7, @@same_part
	slt	t7, a1, t6
	bnez	t7, @@same_part
	addiu	t2, t2, 1
	sb	t2, 0x11F9(t1)
	addiu	t5, t5, 4
	lw	t6, 0x958(t5)
@@same_part:
	addiu	t0, t0, -2
	sltiu	t7, t0, 10
	beqz	t7, @@out
	lw	t8, 0x318(t5)		; first moment, -1 behind the last part
	lw	t9, 0xF98(t5)		; x
	li	v0, -1
	beq	t8, v0, @@out
	slt	v0, t8, a1
	beqz	v0, @@put
	subu	v0, a1, t8
	lw	v1, 0x15D8(t5)		; width
	subu	t6, t6, t8
	multu	v0, v1
	mflo	v0
	nop
	nop
	divu	v0, t6
	mflo	v0
	addu	t9, t9, v0
@@put:
	sll	v0, t0, 2
	addu	v0, v0, t0
	sll	v0, v0, 2
	addu	v0, t1, v0
	sh	t9, 0x1068(v0)		; both frames
	sh	t9, 0x1130(v0)
@@out:
	jr	ra
	nop

; Subtitles (asm/subs.asm). 800CD4E8-800CD4F7: two more places of gate names that have moved.
.org 0x800127F0 + 3 * 4			; jump table of the file index: group 3 was not in use
	.word	subs_case
.org 0x800CD4E8
	.word	0, 0, 0, 0
.org 0x8006A1FC
	jal	movie_run
.org 0x8006A39C
	jal	movie_frame
.org 0x8006A698
	jal	movie_strip
.org 0x8006AA78
	jal	movie_read
	lw	v0, 8(v0)
.org 0x80067E6C
	j	voice_call
	nop
.org 0x80068094
	jal	voice_position
.org 0x8006258C
	jal	voice_draw

.close

; ==================================================================== payload

.create BIN_OUT, PAYLOAD
.if PAYLOAD != PAYLOAD_AT
	.error "tools/engine.py has another address for the payload"
.endif

	.incbin MOVED_BIN		; strings that needed more room than their old place has (tools/insert.py)
.align 4

; ---- draw_cells(battle work area, string, first cell, cells): text into cells of the unit window ----
draw_cells:
	sll	t0, a2, 4
	sll	t1, a2, 2
	addu	t0, t0, t1
	addu	a2, a0, t0
	lw	a0, 0(a0)		; ctx
	lui	t2, 5
	lw	t1, 0xEC(a0)		; which of the two frames is being built
	ori	t2, t2, 0x8000 + 0x5AE0
	beqz	t1, put_cells
	addu	a2, a2, t2
	addiu	a2, a2, 2020

; ---- put_cells(ctx, string, u of the first sprite, cells) ----
put_cells:
	addiu	sp, sp, -0x28
	sw	s0, 0x10(sp)
	sw	s1, 0x14(sp)
	sw	s2, 0x18(sp)
	sw	s3, 0x1C(sp)
	sw	ra, 0x20(sp)
	move	s0, a1
	move	s1, a0
	move	s2, a2
	move	s3, a3
draw_cells_next:
	move	a0, s1
	lhu	a1, 0(s0)
	jal	0x80019A7C
	addiu	s0, s0, 2
draw_cells_return:
	srl	t0, v0, 5
	andi	t0, t0, 0x1F
	sll	t1, t0, 1
	addu	t1, t1, t0
	sll	t1, t1, 2
	sb	t1, 0(s2)		; column * 12
	andi	t0, v0, 0x1F
	sll	t1, t0, 1
	addu	t1, t1, t0
	sll	t1, t1, 2
	subu	t1, t1, t0
	sb	t1, 1(s2)		; row * 11
	srl	t0, v0, 9
	andi	t0, t0, 6
	addu	t0, t0, s1
	lui	t1, 1
	addu	t0, t0, t1
	lhu	t0, 0x1058(t0)
	addiu	s3, s3, -1
	sh	t0, 2(s2)		; the bit plane's palette
	bnez	s3, draw_cells_next
	addiu	s2, s2, 20
	lw	s0, 0x10(sp)
	lw	s1, 0x14(sp)
	lw	s2, 0x18(sp)
	lw	s3, 0x1C(sp)
	lw	ra, 0x20(sp)
	nop
	jr	ra
	addiu	sp, sp, 0x28

; ---- write_date(year of Showa, month, day) > v0 = "Apr 21, 1969"; without a month or day only the year ----
; The gaps are three pixels like a space, but two in May and from March 20 on: so the widest, "May 30, 1969", is just 60 pixels.
write_date:
	la	v0, date_text
	li	t0, 0x01010101
	sw	t0, 0(v0)
	sw	t0, 4(v0)
	sw	t0, 8(v0)
	sw	t0, 12(v0)
	move	t0, v0
	addiu	t1, a1, -1
	sltiu	t2, t1, 12
	beqz	t2, @@year
	addiu	t2, a2, -1
	sltiu	t2, t2, 31
	beqz	t2, @@year
	sll	t2, t1, 1
	addu	t2, t2, t1
	la	t1, months
	addu	t1, t1, t2
	lbu	t2, 0(t1)
	lbu	t3, 1(t1)
	lbu	t4, 2(t1)
	li	t5, 0x06		; "move on by the next byte's pixels"
	sb	t2, 0(t0)
	sb	t3, 1(t0)
	sb	t4, 2(t0)
	sb	t5, 3(t0)
	xori	t6, a1, 5
	sltiu	t6, t6, 1		; 1 in May
	xori	t3, a1, 3
	sltiu	t2, a2, 20
	or	t3, t3, t2
	sltiu	t3, t3, 1		; 1 from March 20 on
	or	t6, t6, t3
	xori	t6, t6, 3		; 2 for those, else 3
	sb	t6, 4(t0)
	li	t3, 10
	divu	a2, t3
	addiu	t0, t0, 5
	mflo	t1
	mfhi	t2
	beqz	t1, @@ones
	addiu	t1, t1, '0'
	sb	t1, 0(t0)
	addiu	t0, t0, 1
@@ones:
	addiu	t2, t2, '0'
	sb	t2, 0(t0)
	sltiu	t1, a2, 10		; a day of one digit leaves room for three pixels in every month
	or	t6, t6, t1
	li	t1, ','
	sb	t1, 1(t0)
	sb	t5, 2(t0)
	sb	t6, 3(t0)
	addiu	t0, t0, 4
@@year:
	li	t1, '1'
	sb	t1, 0(t0)
	li	t1, '9'
	sb	t1, 1(t0)
	li	t3, 99			; not known: Yukino Hojo's
	beq	a0, t3, @@unknown
	li	t1, '?'
	addiu	a0, a0, 25		; Showa 1 = 1926
	li	t3, 10
	divu	a0, t3
	mflo	t1
	mfhi	t2
	addiu	t1, t1, '0'
	addiu	t2, t2, '0'
	sb	t1, 2(t0)
	jr	ra
	sb	t2, 3(t0)
@@unknown:
	sb	t1, 2(t0)
	jr	ra
	sb	t1, 3(t0)

; ---- status_date(battle work area, member): the birthday, in place of three numbers between labels ----
status_date:
	addiu	sp, sp, -0x18
	sw	ra, 0x10(sp)
	sw	s0, 0x14(sp)
	move	s0, a0
	lw	t0, 0(s0)		; ctx
	lui	t1, 1
	lw	t2, 0xEC(t0)
	addu	t1, t1, t0
	sll	t0, a1, 2
	addu	t1, t1, t0
	lbu	a0, 0x5048(t1)
	lbu	a1, 0x5049(t1)
	lbu	a2, 0x504A(t1)
	lui	t3, 5
	ori	t3, t3, 0x8000 + 0x6AA8
	beqz	t2, @@first_frame
	addu	t3, t3, s0
	addiu	t3, t3, 720
@@first_frame:
	li	t1, 0x58		; an empty place in the sheet of digits
	li	t2, 6
@@digit:
	sb	t1, 0(t3)
	addiu	t2, t2, -1
	bnez	t2, @@digit
	addiu	t3, t3, 20
	jal	write_date
	nop
	move	a1, v0
	move	a0, s0
	li	a2, 10
	jal	draw_cells
	li	a3, 6
	lw	ra, 0x10(sp)
	lw	s0, 0x14(sp)
	jr	ra
	addiu	sp, sp, 0x18

; ---- story_date(-, -, year, month), day at 0x10(sp), s4 = first digit sprite; called for every frame ----
; The digits are 0 pixels wide now. The colour of the first one holds the date that the cells behind them show; the
; game's setup fills it with 7F, which is no date.
story_date:
	lw	t0, 0x10(sp)
	lw	a0, 0x6428(sp)		; ctx, in the caller's frame
	lw	t1, 4(s4)
	andi	t2, a2, 0xFF
	sll	t3, a3, 8
	or	t2, t2, t3
	sll	t3, t0, 16
	or	t2, t2, t3
	xor	t1, t1, t2
	sll	t1, t1, 8
	beqz	t1, keep_cells
	nop
	addiu	sp, sp, -0x18
	sw	ra, 0x10(sp)
	sw	a0, 0x14(sp)
	sb	a2, 4(s4)
	sb	a3, 5(s4)
	sb	t0, 6(s4)
	move	a0, a2
	move	a1, a3
	jal	write_date
	move	a2, t0
	lw	a0, 0x14(sp)
	move	a1, v0
	addiu	a2, s4, 6 * 20 + 12
	jal	put_cells
	li	a3, 5
	lw	ra, 0x10(sp)
	nop
	jr	ra
	addiu	sp, sp, 0x18

; ---- keep_cells(ctx), s4 = first digit sprite: the cells of date and place count as just looked up ----
; They are looked up once and then shown for a whole scene; after a dozen messages their slots would be taken.
PLACE_SPRITES	equ (0x120)		; from the first digit sprite
keep_cells:
	lui	t0, 1
	addu	t0, t0, a0		; + 0x1058: the palettes of the four bit planes
	la	t1, sequence
	lhu	t1, 0(t1)
	addiu	t2, s4, 6 * 20 + 12	; behind the digits: five sprites of the date, then six of the place
	li	t3, 11
@@next:
	lhu	t4, 2(t2)
	move	t5, zero
	move	t6, t0
@@find_plane:
	lhu	t7, 0x1058(t6)
	addiu	t6, t6, 2
	beq	t7, t4, @@found
	addiu	t5, t5, 1
	sltiu	t7, t5, 4
	bnez	t7, @@find_plane
	nop
	b	@@skip
	nop
@@found:				; t5 = plane + 1
	lbu	t6, 1(t2)
	li	t8, 373
	multu	t6, t8
	mflo	t6
	lbu	t7, 0(t2)
	srl	t6, t6, 12		; / 11 = row
	addiu	t6, t6, -FIRST_ROW
	sltiu	t8, t6, PLACES / PER_ROW
	beqz	t8, @@skip
	li	t8, 171
	multu	t7, t8
	mflo	t7
	srl	t7, t7, 11		; / 12 = column
	sltiu	t8, t7, PER_ROW
	beqz	t8, @@skip
	sll	t8, t6, 4
	sll	t9, t6, 2
	addu	t8, t8, t9
	addu	t8, t8, t6		; row * 21
	addu	t8, t8, t7
	sll	t8, t8, 2
	addu	t8, t8, t5
	sll	t8, t8, 3
	la	t9, slots - 8
	addu	t8, t8, t9
	sh	t1, 6(t8)
@@skip:
	addiu	t3, t3, -1
	li	t8, 6
	bne	t3, t8, @@same_row
	addiu	t2, t2, 20
	addiu	t2, t2, PLACE_SPRITES - 11 * 20
@@same_row:
	bnez	t3, @@next
	nop
	jr	ra
	nop

; ---- store_name(work area of the name screen): two letters a pair, at most 3 pairs for each part ----
; Given name, 07; 07, surname; each filled with 7F to whole pairs. (The Japanese stores the surname first.)
store_name:
	lui	t0, 1
	lw	t1, 0(a0)
	ori	t0, t0, 0x1074
	addu	t0, t0, t1		; t0 = where the next byte goes
	move	t9, t0
	move	t8, zero
	addiu	a0, a0, 0x3A98 + 14	; five pairs each, one letter in a pair: the surname, 14 bytes on the given name
@@part:
	addiu	t1, a0, 8		; the last pair that isn't empty
	li	t2, 0x4081		; the full-width space, as the halfword that is read
	li	t3, 5
@@skip_empty:
	lhu	t4, 0(t1)
	nop
	bne	t4, t2, @@have_end
	nop
	addiu	t3, t3, -1
	bnez	t3, @@skip_empty
	addiu	t1, t1, -2
@@have_end:				; t3 = letters
	li	t5, 7
	beqz	t8, @@letters
	nop
	sb	t5, 0(t0)
	addiu	t0, t0, 1
@@letters:
	beqz	t3, @@letters_done
	move	t1, a0
@@put_letter:
	lbu	t4, 0(t1)
	addiu	t1, t1, 2
	sltiu	t6, t4, 0x80
	bnez	t6, @@is_letter
	addiu	t3, t3, -1
	li	t4, ' '
@@is_letter:
	sb	t4, 0(t0)
	bnez	t3, @@put_letter
	addiu	t0, t0, 1
@@letters_done:
	bnez	t8, @@part_done
	nop
	sb	t5, 0(t0)
	addiu	t0, t0, 1
@@part_done:
	li	t5, 0x7F
	andi	t4, t0, 1
	beqz	t4, @@whole
	nop
	sb	t5, 0(t0)
	addiu	t0, t0, 1
@@whole:
	bnez	t8, @@done
	subu	t4, t0, t9
	srl	t4, t4, 1
	sh	t4, 0x10(t9)		; pairs of the given name
	li	t8, 1
	b	@@part
	addiu	a0, a0, -14
@@done:
	li	t4, '|'
	sb	t4, 0(t0)
	sb	t4, 1(t0)
	sb	zero, 2(t0)
	jr	ra
	nop

months:	.ascii "JanFebMarAprMayJunJulAugSepOctNovDec"
.align 4
date_text:	.word 0, 0, 0, 0

; ---- init(ctx, character table) ----
init:
	li	t0, CTX_TABLE
	addu	t0, a0, t0
	addiu	t1, a1, 1932 * 2
@@table:
	lhu	t2, 0(a1)
	addiu	a1, a1, 2
	sh	t2, 0(t0)
	bne	a1, t1, @@table
	addiu	t0, t0, 2
	la	t0, sequence
	la	t1, PAYLOAD
@@clear:
	sw	zero, 0(t0)
	addiu	t0, t0, 4
	bne	t0, t1, @@clear
	nop
	la	t0, buckets
	li	t1, 128
	li	t2, NONE
@@bucket:
	sh	t2, 0(t0)
	addiu	t1, t1, -1
	bnez	t1, @@bucket
	addiu	t0, t0, 2
	jr	ra
	nop

; ---- lookup(ctx, code): the glyph as plane << 10 | column << 5 | row, 0 = blank ----
lookup_technique:
	addiu	v0, a1, 0x1BC0
	lhu	a1, 0(v0)
	nop
lookup:
	andi	t0, a1, 0x8080
	beqz	t0, ascii
	li	t1, 0x8140		; what some callers pass behind the end of a string
	beq	a1, t1, @@blank
	nop
	ori	t1, zero, 0xFFFF	; a two-byte character: the game's own search
	j	0x80019A84
	move	t0, zero
@@blank:
	jr	ra
	move	v0, zero

ascii:
	addiu	sp, sp, -0x60
	sw	s0, 0x10(sp)
	sw	s1, 0x14(sp)
	sw	s2, 0x18(sp)
	sw	s3, 0x1C(sp)
	sw	s4, 0x20(sp)
	sw	s5, 0x24(sp)
	sw	s6, 0x28(sp)
	sw	s7, 0x2C(sp)
	sw	fp, 0x30(sp)
	sw	v0, 0x34(sp)
	sw	ra, 0x3C(sp)

	; a new mode: nothing is pinned any more
	li	t0, CTX_MODE
	addu	t0, a0, t0
	lbu	t1, 0(t0)
	la	t2, last_mode
	lbu	t3, 0(t2)
	la	t4, slots
	beq	t1, t3, @@same_mode
	li	t5, SLOT_COUNT
	sb	t1, 0(t2)
@@unpin:
	lhu	t6, 4(t4)
	addiu	t5, t5, -1
	andi	t6, t6, 0x7FFF
	sh	t6, 4(t4)
	bnez	t5, @@unpin
	addiu	t4, t4, 8
@@same_mode:

	; who asks, and where is its string
	la	t0, sites
@@find_site:
	lw	t1, 0(t0)
	nop
	beqz	t1, @@return_blank
	nop
	bne	t1, ra, @@find_site
	addiu	t0, t0, 12
	lbu	t3, -4(t0)
	lbu	s6, -3(t0)		; s6 = flags
	addu	t3, sp, t3
	lw	s0, 0(t3)
	lw	t2, -8(t0)
	la	t0, sequence
	addu	s0, s0, t2		; s0 = address of the pair asked for
	lhu	t1, 0(t0)
	nop
	addiu	t1, t1, 1
	sh	t1, 0(t0)

	; the line it belongs to
	andi	t0, s6, F_SINGLE
	bnez	t0, @@new_state
	la	s1, states
	li	t0, LINE_COUNT
@@find_state:
	lw	t1, ST_NEXT(s1)
	addiu	t0, t0, -1
	beq	t1, s0, @@go_on
	nop
	bnez	t0, @@find_state
	addiu	s1, s1, ST_SIZE
@@new_state:
	la	t0, next_state
	lhu	t1, 0(t0)
	la	s1, states
	addu	s1, s1, t1
	addiu	t1, t1, ST_SIZE
	li	t2, LINE_COUNT * ST_SIZE
	bne	t1, t2, @@state_ok
	nop
	move	t1, zero
@@state_ok:
	b	@@new_line
	sh	t1, 0(t0)
@@go_on:
	lbu	t2, -1(s0)
	lbu	t1, 0(s0)
	sltiu	t2, t2, 0x80
	beqz	t2, @@new_line		; right behind a story code a line starts, whatever stopped here before
	lw	t2, ST_END(s1)
	nop
	sltu	t2, s0, t2
	bnez	t2, @@draw		; still inside its text
	sltiu	t1, t1, 2
	bnez	t1, @@draw		; padding behind the text
	nop
@@new_line:
	sw	s0, ST_SRC(s1)
	sw	zero, ST_SUB(s1)
	sw	zero, ST_PEN(s1)
	sw	zero, ST_ENDED(s1)
	li	t0, -1
	sw	t0, ST_END(s1)
	addiu	t0, s1, ST_ROWS
	li	t1, 11
@@clear_rows:
	sw	zero, 0(t0)
	addiu	t1, t1, -1
	bnez	t1, @@clear_rows
	addiu	t0, t0, 4
	andi	t1, s6, F_SINGLE
	beqz	t1, @@whole_line
	lbu	t0, 0(s0)
	la	t1, letters - 0x20 * 12		; one letter in the middle of its cell
	sll	t2, t0, 3
	sll	t3, t0, 2
	addu	t2, t2, t3
	addu	t1, t1, t2
	lbu	t2, 0(t1)
	li	t1, 12
	subu	t1, t1, t2
	srl	t1, t1, 1
	la	t2, single
	sb	t1, 1(t2)
	sb	t0, 2(t2)
	b	@@draw
	sw	t2, ST_SRC(s1)
@@whole_line:				; 02-05 nn: the text stands in the list `long_texts`
	lbu	t1, 1(s0)
	addiu	t0, t0, -2
	sltiu	t2, t0, 4
	beqz	t2, @@draw
	sll	t0, t0, 8
	or	t0, t0, t1
	sll	t0, t0, 1
	la	t1, long_texts
	addu	t0, t0, t1
	lhu	t0, 0(t0)
	addiu	t2, s0, 2
	addu	t0, t0, t1
	sw	t0, ST_SRC(s1)
	sw	t2, ST_END(s1)

	; draw letters until this cell is full
@@draw:
	addiu	t0, s0, 2
	la	t1, states			; an older text in the same buffer may have stopped here: forget it
	li	t2, LINE_COUNT
@@forget:
	lw	t3, ST_NEXT(t1)
	addiu	t2, t2, -1
	bne	t3, t0, @@other
	nop
	sw	zero, ST_NEXT(t1)
@@other:
	bnez	t2, @@forget
	addiu	t1, t1, ST_SIZE
	sw	t0, ST_NEXT(s1)
	lw	s2, ST_PEN(s1)
	lw	s3, ST_SRC(s1)
	lw	s4, ST_SUB(s1)
	addiu	s5, s1, ST_ROWS
@@fill:
	slti	t0, s2, 12
	beqz	t0, @@cell
	nop
	beqz	s4, @@from_text
	nop
	lbu	t1, 0(s4)
	addiu	s4, s4, 1
	bnez	t1, @@letter
	nop
	move	s4, zero
@@from_text:
	lw	t0, ST_ENDED(s1)
	lbu	t1, 0(s3)
	bnez	t0, @@cell
	sltiu	t0, t1, 2		; 00 end, 01 padding
	bnez	t0, @@end
	li	t0, '|'
	beq	t1, t0, @@end
	li	t0, '_'
	beq	t1, t0, @@end
	sltiu	t0, t1, 0x80		; a story code (B1 new line)
	beqz	t0, @@end		; s3 stays on the code: ST_END one byte later took a new text there for this one
	nop
	addiu	s3, s3, 1
	li	t0, 0x7F		; filler without width
	beq	t1, t0, @@fill
	li	t0, 'w'
	beq	t1, t0, @@number
	sltiu	t0, t1, 0x20
	beqz	t0, @@letter
	li	t0, 6			; 06 nn: move on by nn pixels
	bne	t1, t0, @@name_mark
	lbu	t2, 0(s3)
	addiu	s3, s3, 1
	andi	t0, s6, F_LEFT
	bnez	t0, @@fill
	nop
	b	@@fill
	addu	s2, s2, t2
@@name_mark:				; 07 ends the given name and starts the surname: a space where they meet
	li	t0, 7
	bne	t1, t0, @@pair
	lbu	t2, -2(s3)
	li	t0, 0x7F
	bne	t2, t0, @@before
	nop
	lbu	t2, -3(s3)
@@before:
	nop
	bne	t2, t1, @@fill
	li	t1, ' '
	b	@@letter
	nop
@@pair:
	addiu	t1, t1, -8		; 08-1F: two or three letters
	sll	t1, t1, 2
	la	s4, pairs
	b	@@fill
	addu	s4, s4, t1
@@number:
	andi	t0, s6, F_NUMBER
	beqz	t0, @@letter
	lbu	t2, 0(s3)
	nop
	addiu	t2, t2, -'0'
	sltiu	t0, t2, 8
	beqz	t0, @@letter
	sll	t2, t2, 1
	addiu	s3, s3, 1
	lw	t0, 0x18(sp)		; the caller's s2
	lui	t3, 6
	addu	t0, t0, t3
	addu	t0, t0, t2
	lhu	t0, 0x1EFC(t0)
	la	s4, digits + 7
	li	t3, 10
@@digit:
	divu	t0, t3
	mfhi	t2
	mflo	t0
	addiu	s4, s4, -1
	addiu	t2, t2, '0'
	bnez	t0, @@digit
	sb	t2, 0(s4)
	b	@@fill
	nop
@@letter:
	addiu	t1, t1, -0x20		; 12 bytes each: advance, 11 rows
	sll	t2, t1, 3
	sll	t1, t1, 2
	addu	t1, t1, t2
	la	t2, letters
	addu	t2, t2, t1
	lbu	t3, 0(t2)
	move	t4, s5
	li	t6, 11
@@letter_row:
	lbu	t7, 1(t2)
	lw	t8, 0(t4)
	sllv	t7, t7, s2
	or	t8, t8, t7
	sw	t8, 0(t4)
	addiu	t6, t6, -1
	addiu	t2, t2, 1
	bnez	t6, @@letter_row
	addiu	t4, t4, 4
	b	@@fill
	addu	s2, s2, t3
@@end:
	lw	t0, ST_END(s1)
	li	t1, -1
	bne	t0, t1, @@cell
	sw	t1, ST_ENDED(s1)
	sw	s3, ST_END(s1)

	; cut the cell off: its rows go to the stack, 0x40-0x55
@@cell:
	addiu	s2, s2, -12
	bgez	s2, @@pen_ok
	nop
	move	s2, zero
@@pen_ok:
	sw	s2, ST_PEN(s1)
	sw	s3, ST_SRC(s1)
	sw	s4, ST_SUB(s1)
	addiu	t0, sp, 0x40
	li	t1, 11
	move	s2, zero		; s2 = hash
	move	t2, zero		; all rows or-ed
@@cut:
	lw	t3, 0(s5)
	addiu	t1, t1, -1
	srl	t4, t3, 12
	sw	t4, 0(s5)
	andi	t3, t3, 0xFFF
	sh	t3, 0(t0)
	or	t2, t2, t3
	sll	t4, s2, 5
	addu	s2, s2, t4
	addu	s2, s2, t3
	addiu	t0, t0, 2
	bnez	t1, @@cut
	addiu	s5, s5, 4
	beqz	t2, @@return_blank
	srl	t0, s2, 11
	xor	t0, t0, s2
	andi	t0, t0, 127
	sll	t0, t0, 1
	la	s5, buckets
	addu	s5, s5, t0		; s5 = its bucket

	; has it been drawn already?
	lhu	s0, 0(s5)
@@search:
	li	t0, NONE
	la	s1, slots
	beq	s0, t0, @@new_cell
	sll	t0, s0, 3
	addu	s1, s1, t0
	lw	t0, 0(s1)
	nop
	beq	t0, s2, @@compare
	nop
@@search_next:
	lhu	s0, 4(s1)
	b	@@search
	andi	s0, s0, NONE
@@compare:
	jal	cell_place
	addiu	t0, sp, 0x40
	li	t1, 11
@@compare_row:
	lhu	t2, 0(t0)
	addiu	t0, t0, 2
	li	t3, 3
@@compare_part:
	andi	t4, t2, 15
	sll	t4, t4, 1
	addu	t4, t4, t9
	lhu	t4, 0(t4)
	lhu	t5, 0(v1)
	sllv	t4, t4, a2
	and	t5, t5, t8
	bne	t4, t5, @@search_next
	addiu	v1, v1, 2
	addiu	t3, t3, -1
	bnez	t3, @@compare_part
	srl	t2, t2, 4
	addiu	t1, t1, -1
	bnez	t1, @@compare_row
	nop
	b	@@have_cell
	lhu	t2, 4(s1)

	; no: take the next slot that nobody has asked for lately
@@new_cell:
	la	t0, hand
	lhu	s0, 0(t0)
	la	t1, sequence
	lhu	t1, 0(t1)
	li	t2, SLOT_COUNT
	li	t5, -1			; the oldest slot that isn't pinned: its age, t6 = its number
	li	t7, -1			; the oldest pinned one, t8 = its number
@@next_slot:
	addiu	s0, s0, 1
	sltiu	t3, s0, SLOT_COUNT
	bnez	t3, @@in_range
	nop
	move	s0, zero
@@in_range:
	sll	t3, s0, 3
	la	s1, slots
	addu	s1, s1, t3
	lhu	t3, 4(s1)
	lhu	t4, 6(s1)
	andi	t9, t3, USED
	beqz	t9, @@take
	subu	t4, t1, t4
	andi	t4, t4, 0xFFFF
	andi	t9, t3, PINNED
	bnez	t9, @@pinned
	sltiu	t9, t4, KEEP
	beqz	t9, @@take
	slt	t9, t5, t4
	beqz	t9, @@count
	nop
	move	t5, t4
	b	@@count
	move	t6, s0
@@pinned:
	slt	t9, t7, t4
	beqz	t9, @@count
	nop
	move	t7, t4
	move	t8, s0
@@count:
	addiu	t2, t2, -1
	bnez	t2, @@next_slot
	nop
	slti	t9, t5, KEEP_TEXT	; all are in use: the oldest text, but not what may still be on the screen
	beqz	t9, @@chosen
	move	s0, t6
	bltz	t7, @@chosen
	nop
	move	s0, t8			; then the oldest label
@@chosen:
	sll	t3, s0, 3
	la	s1, slots
	addu	s1, s1, t3
	lhu	t3, 4(s1)
	nop
@@take:
	sh	s0, 0(t0)
	andi	t4, t3, USED
	beqz	t4, @@unlinked
	lw	t4, 0(s1)		; out of its old bucket
	nop
	srl	t5, t4, 11
	xor	t5, t5, t4
	andi	t5, t5, 127
	sll	t5, t5, 1
	la	t6, buckets
	addu	t6, t6, t5
@@walk:
	lhu	t5, 0(t6)
	nop
	andi	t7, t5, NONE
	beq	t7, s0, @@unlink
	sll	t7, t7, 3
	la	t6, slots + 4
	b	@@walk
	addu	t6, t6, t7
@@unlink:
	andi	t5, t5, USED | PINNED
	andi	t3, t3, NONE
	or	t5, t5, t3
	sh	t5, 0(t6)
@@unlinked:
	lhu	t2, 0(s5)		; into the new one
	sw	s2, 0(s1)
	ori	t2, t2, USED
	sh	t2, 4(s1)
	sh	s0, 0(s5)

	jal	cell_place
	addiu	t0, sp, 0x40
	move	s3, v1			; draw it into its bit plane of the copy in RAM
	nor	t8, t8, zero
	li	t1, 11
@@put_row:
	lhu	t2, 0(t0)
	addiu	t0, t0, 2
	li	t3, 3
@@put_part:
	andi	t4, t2, 15
	sll	t4, t4, 1
	addu	t4, t4, t9
	lhu	t4, 0(t4)
	lhu	t5, 0(v1)
	sllv	t4, t4, a2
	and	t5, t5, t8
	or	t5, t5, t4
	sh	t5, 0(v1)
	addiu	v1, v1, 2
	addiu	t3, t3, -1
	bnez	t3, @@put_part
	srl	t2, t2, 4
	addiu	t1, t1, -1
	bnez	t1, @@put_row
	nop
	jal	cell_index		; and send that place to VRAM
	nop
	la	a0, rectangle
	sll	t2, t1, 1
	addu	t2, t2, t1
	addiu	t2, t2, 960
	sh	t2, 0(a0)
	sll	t2, t0, 3
	sll	t3, t0, 1
	addu	t2, t2, t3
	addu	t2, t2, t0
	addiu	t2, t2, 256
	sh	t2, 2(a0)
	li	t2, 3
	sh	t2, 4(a0)
	li	t2, 11
	sh	t2, 6(a0)
	jal	LoadImage
	move	a1, s3
	lhu	t2, 4(s1)

@@have_cell:				; t2 = its link and flags
	la	t0, sequence
	lhu	t0, 0(t0)
	andi	t1, s6, F_PIN
	beqz	t1, @@stamp
	sh	t0, 6(s1)
	ori	t2, t2, PINNED
	sh	t2, 4(s1)
@@stamp:
	jal	cell_index
	nop
	b	@@return
	nop
@@return_blank:
	move	v0, zero
@@return:
	lw	s0, 0x10(sp)
	lw	s1, 0x14(sp)
	lw	s2, 0x18(sp)
	lw	s3, 0x1C(sp)
	lw	s4, 0x20(sp)
	lw	s5, 0x24(sp)
	lw	s6, 0x28(sp)
	lw	s7, 0x2C(sp)
	lw	fp, 0x30(sp)
	lw	ra, 0x3C(sp)
	nop
	jr	ra
	addiu	sp, sp, 0x60

; s0 = slot > v1 = its pixels in RAM, a2 = bit plane, t8 = the plane's mask, t9 = spread table. Keeps t0-t3.
cell_place:
	srl	t4, s0, 2
	sll	t5, t4, 6
	sll	t4, t4, 2
	addu	t5, t5, t4		; 68 bytes a place
	la	v1, pixels
	addu	v1, v1, t5
	andi	a2, s0, 3
	li	t8, 0x1111
	sllv	t8, t8, a2
	la	t9, spread
	jr	ra
	nop

; s0 = slot > v0 = glyph index, t0 = font row, t1 = column
cell_index:
	srl	t0, s0, 2
	li	t1, PER_ROW
	divu	t0, t1
	mflo	t0
	mfhi	t1
	addiu	t0, t0, FIRST_ROW
	andi	v0, s0, 3
	sll	v0, v0, 10
	sll	t2, t1, 5
	or	v0, v0, t2
	jr	ra
	or	v0, v0, t0

.include "subs.asm"

; ---- tables ----
.align 4
; Return address of each call, where its string is at that moment, flags. An address missing here gets blank cells.
sites:
	site 0x8003474C, R_S1, -2, F_PIN		; battle: names over the windows
	site draw_cells_return, R_S0, -2, F_PIN		; unit window: rank, birthday; story: date
	site 0x80036E18, R_V0, -17 * 2, F_PIN		; gate name
	site 0x80036F28, R_S3, 0, F_PIN			; walks or floats
	site 0x80037140, R_S3, -2, F_PIN		; weapon
	site 0x800373FC, R_V0, 0, F_LEFT | F_PIN	; status page: techniques (lookup_technique)
	site 0x8003916C, R_S3, 0, F_PIN			; talk: speaker (looked up once, however long somebody talks)
	site 0x80039684, R_FP, 0, F_NUMBER		; talk: text
	site 0x8003E3F0, R_S0, -2, F_PIN		; labels of the status page
	site 0x8003E6B0, R_V0, 0, F_PIN			; turn menu
	site 0x8003E7DC, R_V0, 0, F_PIN			; end of phase
	site 0x8003EB50, R_S0, 0, F_PIN			; unit menu
	site 0x8003ED18, R_S1, 0, F_LEFT | F_PIN	; technique list
	site 0x80043B58, R_S1, -2, 0			; help
	site 0x80045AB8, R_S0, -2, F_PIN		; sortie: names
	site 0x8004728C, R_S0, -2, F_PIN		; sortie: prompt
	site 0x80063C0C, R_S1, 0x94F0, 0		; story: message
	site 0x80064394, R_S1, 0x94EE, 0		; story: message, shown at once
	site 0x80064C84, R_S1, 0x94EE, 0		; story: prompt
	site 0x800665C8, R_S0, -2, F_PIN		; story: choice of a person
	site 0x80066934, R_S0, -2, F_PIN		; story: talk / move
	site 0x800669E4, R_S0, 0, F_PIN
	site 0x80066D30, R_S2, -2, F_PIN		; story: place
	site 0x80067A74, R_S2, -2, F_PIN
	site 0x80067B84, R_S1, -2, F_PIN		; story: speaker
	site 0x80067CC4, R_S2, -2, F_PIN		; story: list of places
	site 0x8006DF7C, R_S2, -2, F_SINGLE | F_PIN	; name entry: letters to pick, the name
	site 0x8006E148, R_S2, -2, F_PIN		; name entry: prompt
	site 0x80081EB4, R_S3, -2, F_PIN		; file screen
	site 0x80088C30, R_S3, 0, F_PIN			; option mode
	.word 0
; four pixels, one bit each > one bit in each of four nibbles
spread:
	.halfword 0x0000, 0x0001, 0x0010, 0x0011, 0x0100, 0x0101, 0x0110, 0x0111
	.halfword 0x1000, 0x1001, 0x1010, 0x1011, 0x1100, 0x1101, 0x1110, 0x1111
.align 4
.include "subs_data.asm"
last_mode:	.word 0xFF
rectangle:	.word 0, 0
digits:		.word 0, 0
single:		.byte 6, 0, 0, 1
letters:	.incbin LETTERS_BIN
.align 4
pairs:		.incbin PAIRS_BIN
one_prompt:	.incbin ONE_BIN		; 24 cells, as the string 80013C34
long_texts:	.incbin LONG_BIN
.align 16
PAYLOAD_END:
.close
