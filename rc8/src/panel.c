/* AULA S75 Pro V1.10, experimental display extension. ARMv6-M Thumb, AAPCS.
   All stock addresses are from the bcc5f633... firmware, not the Windows EXE.
   The scatter loader clears State above the initial stack pointer. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define BYTE(a) (*(volatile u8 *)(a))
#define CALL(a) ((void (*)(void))((a) | 1u))()
#define CTX BYTE(0x200000bc)
#define FLAGS BYTE(0x2000003c)
#define SCREEN BYTE(0x20000239)
#define READY BYTE(0x200002b4)
#define BG 0x0862
#define TRACK 0x21a5
#define WHITE 0xffbd

typedef void (*Fill)(u32,u32,u32,u32,u32);
typedef void (*Glyph)(u32,u32,u32,u32,u32,u32,u32);
#define fill ((Fill)0x7d8f)
#define glyph ((Glyph)0x12829)
typedef struct {
    u16 ttl;
    u16 armed,locked;
    u8 active, return_home, setup, i, task;
    u8 wanted[4], shown[4], drawing, starts, exits, events, fire, phase, divider, rendered;
} State;
static State s;
#define ARMED 0xA72Du
#define LOCKED 0xD51Eu
static int enabled(void) {return s.armed==ARMED && s.locked==0;}
_Static_assert(sizeof(State)<=32,"state exceeds the scatter loader reservation");

extern const u8 __display_start[], __display_end[];
__attribute__((section(".guardword"),used)) const volatile u32 display_sum=0x52433221u;
static int intact(void) {
    u32 sum=0;
    for(const volatile u8 *p=__display_start;p<__display_end;p++) sum+=*p;
    return sum==display_sum;
}
static void leave(void) {
    if (s.active) {s.return_home=1; s.exits++;}
    s.armed=0;
    s.fire=0;s.active=0;
    s.ttl=0;
}

/* One outstanding SET/GET pair. Idle transfers only. The host serializes
   the complete exchange with RGB. Query and stop carry zero sensor bytes. */
void poll(void) {
    volatile u8 *p=(volatile u8*)0x2000135c;
    if (CTX==0 && !(BYTE(0x200000c1)&16) && p[0]==4 && p[1]==0x7d) {
        if(!(FLAGS&1)) {
            if(FLAGS&2) FLAGS &= ~2u;
            return;
        }
        u8 buf[12];
        for(unsigned i=0;i<12;i++)buf[i]=p[i];
        u8 valid=buf[2]==3 && buf[3]==0 && buf[4]=='P' && buf[5]=='C' && buf[6]<=6;
        for(unsigned i=0;i<4;i++) if(buf[8+i]>((buf[6]==1 || buf[6]==6)?(i==3?150:100):0)) valid=0;
        for(unsigned i=12;i<64;i++) if(p[i]) valid=0;
        if(valid && buf[6]==3 && (s.locked || !intact())) {
            leave(); s.locked=LOCKED; valid=0;
        }
        if(valid && (buf[6]==1 || buf[6]==6) && (!enabled() || READY!=1 || SCREEN!=1))valid=0;
        if(valid) {
            if(buf[6]==4) {leave(); s.locked=LOCKED;}
            else if(buf[6]==3) {s.armed=ARMED; s.ttl=60000;}
            else if(!buf[6]) leave();
            else if((buf[6]==1 || buf[6]==6)) {
                if(!s.active) {
                    s.starts++; s.setup=0; s.task=0; s.i=0;
                    for(unsigned i=0;i<4;i++)s.shown[i]=255;
                }
                for(unsigned i=0;i<4;i++)s.wanted[i]=buf[8+i];
                if(!s.fire)s.rendered=s.phase-1;
                s.fire=buf[6]==6;s.active=1; s.return_home=0; s.ttl=60000;
            }
            if(buf[6]==5) {
                p[16]=s.active; p[17]=s.setup; p[18]=s.starts; p[19]=s.exits;
                p[20]=s.events; p[21]=READY; p[22]=SCREEN;
                p[23]=s.ttl; p[24]=s.ttl>>8;
                for(unsigned j=0;j<4;j++)p[25+j]=s.shown[j];
            }
            p[12]='P'; p[13]='C'; p[14]='0'; p[15]=buf[6]==6?'8':'4';
        }
        *(volatile u16*)0x200000ca=0; /* reset the stock transfer watchdog */
        p[3]=valid?1:255;
        FLAGS &= ~3u;
        return;
    }
    if((FLAGS&1) && CTX==0 && p[0]==4 && p[1]==32)s.fire=0;
    CALL(0x45fe);
    if(CTX==5)leave();
}
void tick(void) {
    CALL(0x4646);
    if(s.fire && ++s.divider>=32){s.divider=0;s.phase++;}
    if(enabled() && s.ttl && !--s.ttl)leave();
}

static const u16 accent[]={0xff0a,0xfd46,0xfb87,0xfa6a};
static const char labels[4][5]={"CPU ","RAM ","GPU ","TEMP"};
static const char title[]="RX 9070 XT";
__attribute__((noinline,section(".display"))) static void draw(void) {
    /* At most one glyph, one strip of background, or a bar per pass. */
    unsigned a=s.setup;
    if(a<80) {
        fill(BG,0,a*3,134,a*3+2);
        s.setup++;
        return;
    }
    if(a<90) {
        glyph(22+10*(a-80),5,title[a-80],WHITE,BG,16,0);
        s.setup++;
        return;
    }
    if(a==90) {
        fill(0xfe23,7,10,12,15);
        fill(TRACK,6,25,128,25);
        s.setup++;
        return;
    }
    if(a<115) {
        unsigned row=(a-91)/6, j=(a-91)-row*6, y=29+row*52;
        if(j<4)glyph(5+12*j,y+6,labels[row][j],accent[row],BG,24,0);
        else if(j==4)glyph(111,y+6,row==3?'C':'%',accent[row],BG,24,0);
        else if(row==3) {
            fill(accent[row],107,y+6,110,y+9);
            fill(BG,108,y+7,109,y+8);
        }
        s.setup++;
        return;
    }
    unsigned row=s.i, y=29+row*52;
    if(s.task==0) {
        if(s.wanted[row]==s.shown[row]) {s.i=(row+1)&3; return;}
        s.drawing=s.wanted[row];
    }
    unsigned n=s.drawing;
    if(s.task<3) {
        unsigned pos=s.task, tens=n/10;
        unsigned ch=pos==0 ? (n>=100?'1':' ') :
            pos==1 ? (n>=10?'0'+tens%10:' ') : '0'+n%10;
        glyph(56+16*pos,y+2,ch,WHITE,BG,32,0);
        s.task++;
    } else {
        unsigned w=(n>100?100:n)*123/100;
        if(w)fill(accent[row],6,y+38,5+w,y+40);
        if(w<123)fill(TRACK,6+w,y+38,128,y+40);
        s.shown[row]=n;
        s.i=(row+1)&3;
        s.task=0;
    }
}

/* V1.10 RGB planes are 147 halfwords each. Only write verified key slots. */
static unsigned tri(unsigned x){
    x &= 127;
    return x<64 ? x : 127-x;
}
__attribute__((noinline,section(".display"))) static void flame(void){
    volatile u16 *red=(volatile u16*)0x20001838;
    unsigned t=s.phase;
    unsigned spark=((t>>5)*7+3)&15;
    for(unsigned y=0;y<6;y++){
        for(unsigned x=0;x<15;x++){
            if(x==14 && y!=0 && y!=4 && y!=3)continue;
            unsigned slot=105-y*21+x;
            if(y==0 && !((0x7e47u>>x)&1))continue;
            if(y==1 && x==1)continue;
            if(y==2 && x==12)continue;


            int h=111+tri(x*23-t*4+y*7)+tri(x*37+t*3-y*5)-y*55;
            if(h<0)h=0;
            if(h>192)h=192;
            unsigned r=h>96?192:h*2;
            unsigned g=(h*h*h)>>16;
            unsigned b=0;
            if(x==spark && y>=2){
                int d=(int)(t&31)-(int)(y-2)*5-3;
                if(d<0)d=-d;
                if(d<4){r=210-d*40;g=144-d*35;b=18-d*5;}
            }
            red[slot]=r;red[147+slot]=g;red[294+slot]=b;
        }
    }
}
void service(void) {
    if(!enabled() && !s.return_home){CALL(0x104e0);return;}
    if(s.active && (READY!=1 || SCREEN!=1 || CTX==5))leave();
    if(!s.active) {
        if(s.return_home && READY && SCREEN==1 && CTX!=5)CALL(0xfe96);
        s.return_home=0;
        CALL(0x104e0);
        return;
    }
    /* While the PC owns the home page, discard queued UI redraws.
       Stop, timeout and device mode changes restore stock handling. */
    volatile u8 *queue=(volatile u8*)0x20000234;
    u8 tail=queue[1];
    if(tail<50 && queue[2]!=tail) {queue[2]=tail; s.events++;}
    if(CTX==0)draw();
}
void painter(void) {
    if(!enabled() || !s.active)CALL(0xedfa);
    /* Home-page redraw commands accumulate as the clock advances. Retire
       them while streaming. 0xfe96 rebuilds the home queue on exit. */
    else if(SCREEN==1) BYTE(0x20000219)=BYTE(0x20000218);
}
void radio(void) {
    volatile u8 *wire=(volatile u8*)0x200026bc;
    volatile u8 *p=(volatile u8*)0x200014f5;
    volatile u8 *out=(volatile u8*)0x200014d5;
    CALL(0x5968);
    if(wire[0]!=0x81 || p[0]!=2 || p[1]!=10 || p[3]!='S'||p[4]!='7'||p[5]!='5'||
       p[6]!='P'||p[7]!='C'||(p[8]!='5' && p[8]!='7'))return;
    u8 sum=0;
    for(unsigned i=0;i<31;i++){
        if(wire[i+1]!=p[i] || (i>=13 && p[i]))return;
        sum+=p[i];
    }
    if(sum!=p[31] || wire[32]!=sum || wire[33]!=(u8)(0x81+sum+sum))return;
    for(unsigned i=0;i<4;i++)if(p[9+i]>(i==3?150:100))return;
    if(s.locked || READY!=1 || SCREEN!=1 || CTX!=0 || !intact())return;
    if(!s.active){
        s.starts++;s.setup=s.task=s.i=0;
        for(unsigned j=0;j<4;j++)s.shown[j]=255;
    }
    for(unsigned i=0;i<4;i++)s.wanted[i]=p[9+i];
    s.armed=ARMED;s.ttl=60000;s.active=1;s.return_home=0;
    out[27]='R';out[28]='C';out[29]=p[8];if(!s.fire)s.rendered=s.phase-1;s.fire=p[8]=='7';out[30]=s.setup;
    sum=0;
    for(unsigned i=0;i<31;i++)sum+=out[i];
    out[31]=sum;
}
/* Stock UI calls both effects before service. Never race them for RGB RAM.
   Keep the timer/row ISR untouched. Revert on the next loop after leave(). */
void primary(void){
    if(!s.fire){CALL(0xdbb0);return;}
    if(s.rendered!=s.phase){
        s.rendered=s.phase;
        flame();
    }
}
void secondary(void){
    if(!s.fire)CALL(0xe504);
}
__attribute__((section(".entries"),used))
void (*const functions[])(void)={poll,tick,service,painter,radio,primary,secondary};
