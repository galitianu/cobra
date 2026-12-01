; diag07_ram1loop: like diag06 but with 8255 PC6 = O6 = 0, so in the 80K startup map C000h is
; RAM1 (part of the 4164 bank) instead of video RAM. Used to (a) prove the board is the 80K
; variant (CAS3 pulses during these accesses) and (b) find the 4th CAS-AND term (Fig. A1.15 U52/11).
; Border every 256 loops: white = read-back OK, black = bit 7 wrong, other = bits 6..4 wrong.
;
; (diag06 header follows)
; diag06_vramloop: like diag05_ramloop but on VIDEO RAM at C000h (first screen byte). No stack.
; Sets 8255 PC6 = O6 = 1 right after init so C000h maps video RAM in the startup config.
; Visible check: the top-left 8 pixels flicker between paper and ink if CPU writes land.
;
; (diag05 header follows)
; diag05_ramloop: hammer ONE main-RAM address for scoping the DRAM chips. No stack.
;
; Forever: write 00h to 8000h, read it back, write FFh, read it back.
; The only RAM writes are to 8000h, so a DRAM /WE (pin 3) pulse = one of these writes:
; trigger the scope on it, then look at DIN (pin 2) and DOUT (pin 14) of U43 (bit 7)
; and compare with U44 (bit 6).
;
; Border, updated every 256 loops (~10 ms), shows the read-back result:
;   WHITE = every read matched (all 8 bits)
;   BLACK = bit 7 wrong in at least one read
;   other colours = another bit wrong (colour = bits 6..4 of the error mask)
; On the mono LCD/capture: white = good, black/grey = bad.

        OUTPUT  "diag07_ram1loop.bin"
        ORG     $0000

PORTC   EQU     $FE
CTRL    EQU     $DF
O6      EQU     $00             ; keep O6 = 0 in every OUT (FEh)
ADDR    EQU     $C000

start:  di
        ld      a,$83           ; R bit 7 = 1: keep the startup map
        ld      r,a
        ld      bc,0            ; ~0.5 s settle before the 8255
settle: dec     bc
        ld      a,b
        or      c
        jr      nz,settle
        ld      a,$92
        out     (CTRL),a
        ld      a,7             ; O6 = 0: RAM1 at C000h (80K map), border white
        out     (PORTC),a
        ld      hl,ADDR

batch:  ld      e,0             ; E = OR of all error bits in this batch
        ld      b,0             ; 256 loops
loop:   ld      (hl),$00
        ld      a,(hl)          ; expect 00
        or      e
        ld      e,a
        ld      (hl),$FF
        ld      a,(hl)          ; expect FF
        cpl
        or      e
        ld      e,a
        djnz    loop
        ld      a,e
        or      a
        jr      nz,bad
        ld      a,O6 | 7        ; all good: white
        out     (PORTC),a
        jr      batch
bad:    bit     7,e
        jr      z,other
        ld      a,O6 | 0        ; bit 7 wrong: black
        out     (PORTC),a
        jr      batch
other:  rrca                    ; show error bits 6..4 as the colour
        rrca
        rrca
        rrca
        and     $07
        or      O6
        out     (PORTC),a
        jr      batch

        OUTEND
