ENTRY(poll)
MEMORY {
   ROM (rx) : ORIGIN = 0x1a000, LENGTH = 0x1000
   STATE (rw) : ORIGIN = 0x20002e68, LENGTH = 0x20
}
SECTIONS {
 .text : { KEEP(*(.entries)) KEEP(*(.guardword)) *(.text*) . = ALIGN(2048); __display_start = .; KEEP(*(.display)) *(.rodata*) . = ALIGN(4); __display_end = .; } > ROM
 .data : { *(.data*) } > STATE
 .bss (NOLOAD) : { *(.bss*) *(COMMON) } > STATE
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) }
}
ASSERT(__display_start == 0x1a800,"guard exceeds two pages")
ASSERT(__display_end <= 0x1ac00,"display exceeds one page")
ASSERT(SIZEOF(.data)==0,"No initialized RAM allowed")
ASSERT(SIZEOF(.bss)>0 && SIZEOF(.bss)<=32,"Bad state size")
