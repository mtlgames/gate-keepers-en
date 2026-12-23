; Subtitles for speech without text: the movies and the eight partner endings. Included by asm/text.asm, its data is in
; subs_data.asm; the pictures and their times come from tools/subs.py, design: docs/re/voice.md.
;
; One archive file for each movie and ending holds its lines, drawn, two bits a pixel (0 nothing, 1 black, 2 grey, 3 white):
;   u16 lines, u16 rows (32), u16 y of the first row, u16 0
;   lines x (u16 first, u16 last, u32 offset): movie = frame numbers, ending = sectors since the clip began
;   a line: 16 strips of 16 pixels, each a word whose bit n says that row n has a word of pixels, then those words
; The game's own loader fetches it before the movie or the clip starts (group 3, a number the game never uses).

SUBS_GROUP	equ 3
FIRST_ENDING	equ 26			; index of the first ending; 0-25 are the movies in the order of the game's table
MOVIE_NAMES	equ 0x80015894		; \MO00.STR;1, twelve bytes each
MOVIE_COUNT	equ 26
ENDING_CLIP	equ 0xB9		; first ending as the story's voice routine counts them (A9 0x176)
ENDING_STORY	equ 29
STORY_NUMBER	equ 0x801F5F38		; ctx + 0x15078; ctx is the block at the top of the heap, whose end doesn't move
DrawSync	equ 0x8009EBF4
DrawOTag	equ 0x8009F1E8
DecDCTin	equ 0x8009DEDC
malloc		equ 0x80019C80
free		equ 0x80019C60
load_file	equ 0x8001AF50
play_movie	equ 0x8006A298
position	equ 0x800BCCFC		; sector number of a disc time

; the engine's own words, in the places of gate names that have moved (next to SIZE_AT)
.macro gpw,op,register,address
	op	register, address - GP_VALUE(gp)
.endmacro
subs		equ 0x800CD4E8		; the loaded file or 0
line_at		equ 0x800CD4EC		; movie: next strip of the line on the screen, 0 = none
line_shown	equ 0x800CD4F0		; ending: the line in video memory
now		equ 0x800CD4F4		; movie: number of the frame read last; ending: sectors since the clip began
load_state	equ 0x800CD550		; the loader: 0 idle, 1 loading, 2 done
voice_state	equ 0x800CD8D8
voice_clip	equ 0x800CD8EA		; -1 = none
voice_start	equ 0x800CD8E0

; ---- the loader's index for group 3 (entered by a jump table; a1 = number) ----
subs_case:
	la	v0, subs_index
	j	0x8001AF24
	sll	v1, a1, 2

; ---- subs_load(number): waits for the file; none if there are no lines or the loader is busy ----
subs_load:
	gpw sw, zero, line_at
	gpw sw, zero, line_shown
	gpw sw, zero, subs
	li	t0, -1
	gpw sw, t0, now
	la	t0, subs_index
	sll	t1, a0, 2
	addu	t0, t0, t1
	lbu	t2, 3(t0)
	gpw lbu, t3, load_state
	beqz	t2, @@none
	nop
	bnez	t3, @@none
	addiu	sp, sp, -0x18
	sw	ra, 0x10(sp)
	move	a1, a0
	jal	load_file
	li	a0, SUBS_GROUP
@@wait:
	gpw lbu, t0, load_state
	li	t1, 2
	bne	t0, t1, @@wait
	nop
	gpw sb, zero, load_state
	gpw sw, v0, subs
	lw	ra, 0x10(sp)
	nop
	jr	ra
	addiu	sp, sp, 0x18
@@none:					; the branch from the first test hasn't moved sp yet, the second one has
	beqz	t2, @@out
	nop
	addiu	sp, sp, 0x18
@@out:
	jr	ra
	nop

; ---- subs_free(): forget the file ----
subs_free:
	gpw lw, a0, subs
	gpw sw, zero, line_at
	beqz	a0, @@out
	nop
	gpw sw, zero, subs
	j	free
	nop
@@out:
	jr	ra
	nop

; ---- t0 = file, t1 = time > t2 = the line on the screen then, 0 = none; changes t3-t5 only ----
subs_find:
	lhu	t3, 0(t0)
	addiu	t2, t0, 8
@@next:
	beqz	t3, @@none
	addiu	t3, t3, -1
	lhu	t4, 0(t2)
	lhu	t5, 2(t2)
	sltu	t4, t1, t4
	bnez	t4, @@skip
	sltu	t5, t5, t1
	bnez	t5, @@skip
	nop
	lw	t2, 4(t2)
	jr	ra
	addu	t2, t2, t0
@@skip:
	b	@@next
	addiu	t2, t2, 8
@@none:
	jr	ra
	move	t2, zero

; ==================================================================== movies

; ---- instead of play_movie(ctx, table entry, buffer) ----
movie_run:
	addiu	sp, sp, -0x20
	sw	ra, 0x1C(sp)
	sw	a0, 0x10(sp)
	sw	a1, 0x14(sp)
	sw	a2, 0x18(sp)
	lw	t0, 0(a1)
	li	t1, MOVIE_NAMES
	subu	t0, t0, t1
	li	t1, 12
	divu	t0, t1
	mflo	a0
	jal	subs_load
	nop
	lw	a0, 0x10(sp)
	lw	a1, 0x14(sp)
	lw	a2, 0x18(sp)
	jal	play_movie
	nop
	jal	subs_free
	sw	v0, 0x10(sp)
	lw	v0, 0x10(sp)
	lw	ra, 0x1C(sp)
	nop
	jr	ra
	addiu	sp, sp, 0x20

; ---- a frame has been read from the disc: its number arrives in v0, loaded in the delay slot of the call ----
movie_read:
	nop
	gpw sw, v0, now
	jr	ra
	nop

; ---- instead of DecDCTin: the frame read last is decoded now. No strip of the one before is left ----
movie_frame:
	gpw lw, t0, subs
	gpw lw, t1, now
	beqz	t0, @@out
	move	t9, ra
	jal	subs_find
	nop
	gpw sw, t2, line_at
	move	ra, t9
@@out:
	j	DecDCTin
	nop

; ---- instead of LoadImage(rectangle, strip) in the decoder's callback: 16 columns, 24 bits a pixel, 48 bytes a row ----
movie_strip:
	gpw lw, t0, line_at
	gpw lw, t1, subs
	beqz	t0, @@out
	nop
	lhu	t2, 4(t1)
	lw	t3, 0(t0)
	addiu	t0, t0, 4
	sll	t1, t2, 5			; y * 48
	sll	t2, t2, 4
	addu	t1, t1, t2
	addu	t1, t1, a1
	la	t8, shades
@@row:
	beqz	t3, @@done
	andi	t2, t3, 1
	beqz	t2, @@next
	srl	t3, t3, 1
	lw	t4, 0(t0)
	addiu	t0, t0, 4
	move	t5, t1
@@pixel:
	andi	t6, t4, 3
	beqz	t6, @@clear
	addu	t6, t6, t8
	lbu	t6, 0(t6)
	nop
	sb	t6, 0(t5)
	sb	t6, 1(t5)
	sb	t6, 2(t5)
@@clear:
	srl	t4, t4, 2
	bnez	t4, @@pixel
	addiu	t5, t5, 3
@@next:
	b	@@row
	addiu	t1, t1, 48
@@done:
	gpw sw, t0, line_at
@@out:
	j	LoadImage
	nop

; ==================================================================== partner endings

; ---- in front of the story's voice routine 80067E6C(clip, work): -1 = go on, -2 and -3 = stop ----
voice_call:
	sll	t0, a0, 16
	sra	t0, t0, 16
	li	t1, -1
	beq	t0, t1, @@poll
	addiu	t2, t0, -ENDING_CLIP
	bltz	t0, @@stop
	sltiu	t1, t2, 8
	beqz	t1, @@out
	lui	t3, STORY_NUMBER >> 16		; story 4 has clips with the same numbers
	lhu	t3, STORY_NUMBER & 0xFFFF(t3)
	li	t1, ENDING_STORY
	bne	t3, t1, @@out
	nop
	addiu	sp, sp, -0x20
	sw	a0, 0x10(sp)
	sw	a1, 0x14(sp)
	sw	ra, 0x18(sp)
	jal	subs_free
	sw	t2, 0x1C(sp)
	lw	a0, 0x1C(sp)
	jal	subs_load
	addiu	a0, a0, FIRST_ENDING
	b	@@back
	nop
@@poll:
	gpw lw, t0, voice_state
	gpw lh, t2, voice_clip
	bnez	t0, @@out
	nop
	bne	t2, t1, @@out
	nop
@@stop:
	addiu	sp, sp, -0x20
	sw	a0, 0x10(sp)
	sw	ra, 0x18(sp)
	jal	subs_free
	sw	a1, 0x14(sp)
@@back:
	lw	a0, 0x10(sp)
	lw	a1, 0x14(sp)
	lw	ra, 0x18(sp)
	addiu	sp, sp, 0x20
@@out:
	addiu	sp, sp, -0x38		; the two instructions this call stands on
	j	0x80067E74
	sw	s1, 0x2C(sp)

; ---- instead of position(): remember how far the clip is ----
voice_position:
	addiu	sp, sp, -0x18
	sw	ra, 0x10(sp)
	jal	position
	nop
	gpw lw, t0, voice_start
	lw	ra, 0x10(sp)
	subu	t0, v0, t0
	gpw sw, t0, now
	jr	ra
	addiu	sp, sp, 0x18

; ---- instead of DrawSync(0) behind the last list of a story frame: the line as one sprite over everything ----
voice_draw:
	gpw lw, t0, subs
	gpw lw, t1, now
	beqz	t0, @@sync
	nop
	addiu	sp, sp, -0x20
	sw	ra, 0x1C(sp)
	sw	s0, 0x18(sp)
	jal	subs_find
	sw	s1, 0x14(sp)
	beqz	t2, @@done
	move	s0, t2
	gpw lw, t3, line_shown
	nop
	beq	t3, s0, @@show
	nop
	jal	malloc
	li	a0, 0x1000
	beqz	v0, @@done
	move	s1, v0
	move	t0, v0
	addiu	t1, v0, 0x1000
@@clear:
	sw	zero, 0(t0)
	addiu	t0, t0, 4
	bne	t0, t1, @@clear
	nop
	move	t0, s0			; next word of the line
	move	t1, s1			; this strip's place in the picture: 8 bytes a strip, 128 a row
	li	t9, 16
@@strip:
	lw	t3, 0(t0)
	addiu	t0, t0, 4
	move	t5, t1
@@row:
	beqz	t3, @@strip_done
	andi	t2, t3, 1
	beqz	t2, @@next
	srl	t3, t3, 1
	lw	t4, 0(t0)
	addiu	t0, t0, 4
	li	t8, 2
	move	t2, t5
@@half:					; 8 pixels: from two bits each to four
	li	t6, 0
	li	t7, 0
@@pixel:
	andi	v1, t4, 3
	sllv	v1, v1, t7
	or	t6, t6, v1
	addiu	t7, t7, 4
	sltiu	v1, t7, 32
	bnez	v1, @@pixel
	srl	t4, t4, 2
	sw	t6, 0(t2)
	addiu	t8, t8, -1
	bnez	t8, @@half
	addiu	t2, t2, 4
@@next:
	b	@@row
	addiu	t5, t5, 128
@@strip_done:
	addiu	t9, t9, -1
	bnez	t9, @@strip
	addiu	t1, t1, 8
	la	a0, line_place
	jal	LoadImage
	move	a1, s1
	la	a0, colour_place
	la	a1, colours
	jal	LoadImage
	nop
	jal	DrawSync
	move	a0, zero
	jal	free
	move	a0, s1
	gpw sw, s0, line_shown
@@show:
	gpw lw, t0, subs
	la	a0, line_sprite
	lhu	t0, 4(t0)
	jal	DrawOTag
	sh	t0, 14(a0)
@@done:
	lw	ra, 0x1C(sp)
	lw	s0, 0x18(sp)
	lw	s1, 0x14(sp)
	addiu	sp, sp, 0x20
	move	a0, zero
@@sync:
	j	DrawSync
	nop
