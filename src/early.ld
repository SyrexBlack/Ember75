ENTRY(early)
SECTIONS {
 . = 0x1ac00;
 .text : { KEEP(*(.entry)) *(.text*) *(.rodata*) . = ALIGN(4); KEEP(*(.expected)) }
 .ram : { *(.data*) *(.bss*) *(COMMON) }
 /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment*) }
}
ASSERT(early == 0x1ac01 || early == 0x1ac00,"wrong early entry")
ASSERT(SIZEOF(.text)<=1024 && SIZEOF(.ram)==0,"invalid emergency page")
