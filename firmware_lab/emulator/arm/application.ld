ENTRY(firmware_main)
SECTIONS {
    . = 0x00100000;
    .text : { KEEP(*(.entry)) *(.text*) *(.rodata*) }
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) }
}
