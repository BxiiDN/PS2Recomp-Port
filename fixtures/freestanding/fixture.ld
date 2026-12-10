/* Minimal PS2 EE layout: code and data in RDRAM from 0x00100000. */
ENTRY(_start)
SECTIONS
{
  . = 0x00100000;
  .text   : { *(.text.startup) *(.text .text.*) }
  .rodata : { *(.rodata .rodata.*) }
  .data   : { *(.data .data.*) *(.sdata .sdata.*) }
  .bss    : { *(.sbss .sbss.*) *(.bss .bss.*) *(COMMON) }
  /DISCARD/ : { *(.MIPS.abiflags) *(.reginfo) *(.comment) *(.note*) *(.pdr) *(.gnu.attributes) }
}
