/* V1.10 only. Placed in its own page, no references to the panel runtime.
   Entered at 077a with the original delay argument, after stock USB init.
   Stock HID SET interrupt owns the HFD transfer to ROM. No flash commands. */
typedef unsigned char u8;
typedef unsigned int u32;
#define WAIT ((void (*)(u32))0x7f79u)
#define FIFO ((volatile u8 *)0x2000135cu)
#define FLAGS (*(volatile u8 *)0x2000003cu)
__attribute__((section(".expected"),used))
const volatile u32 expected=0x33524321;
__attribute__((section(".entry"),used))
void early(u32 original) {
    WAIT(original);
    u32 a=0,b=0;
    for(u32 i=0;i<3072;i++) {
        a+=((const volatile u8 *)0x1a000u)[i];
        b+=a;
    }
    const u32 bad=((b<<16)|(a&65535))!=expected;
    /* Publish a read-only startup beacon. SET reports always take priority.
       The descriptor and interrupt paths remain those of V1.10. */
    u32 irq;
    __asm__ volatile ("mrs %0, primask\n cpsid i" : "=r"(irq) :: "memory");
    if(!(FLAGS&1u)) {
        FIFO[0]='S';FIFO[1]='7';FIFO[2]='5';FIFO[3]='R';
        FIFO[4]='C';FIFO[5]='4';FIFO[6]='U';FIFO[7]='S';
        FIFO[8]='B';FIFO[9]=(u8)bad;
    }
    __asm__ volatile ("msr primask, %0" :: "r"(irq) : "memory");
    /* Leave interrupts enabled during the wait. Keep watchdog serviced. */
    for(u32 i=0;i<4500u || bad;i++) WAIT(1);
    __asm__ volatile ("mrs %0, primask\n cpsid i" : "=r"(irq) :: "memory");
    if(!(FLAGS&1u) && FIFO[0]=='S' && FIFO[5]=='4') {
        for(u32 i=0;i<10;i++) FIFO[i]=0;
        FLAGS &= ~2u;
    }
    __asm__ volatile ("msr primask, %0" :: "r"(irq) : "memory");
}
