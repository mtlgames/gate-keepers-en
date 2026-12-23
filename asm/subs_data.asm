; What asm/subs.asm reads; included by asm/text.asm behind the code.
subs_index:	.incbin SUBS_BIN		; as the game's own tables: BCD minute, second, frame, then the sectors; 0 = no lines
shades:		.byte 0, 0, 0x80, 0xF0
.align 4
; Video memory that nothing uses while an ending plays: x 640-703, y 448-479, its colours at y 480
line_place:	.halfword 640, 448, 64, 32
colour_place:	.halfword 640, 480, 16, 1
colours:	.halfword 0, 0x8000, 0xC210, 0xFBDE, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
line_sprite:	.word 0x05FFFFFF		; a list of one packet: texture page, then the sprite, its colours as they are
	.word	0xE100021A, 0x65808080
	.halfword 24, 0
	.byte	0, 448 - 256
	.halfword 480 << 6 | 640 >> 4
	.halfword 256, 32
