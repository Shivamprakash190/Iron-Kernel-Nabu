/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Generic VM-only DMA-buffer and input primitives; not Nabu hardware. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <linux/input.h>
#include <linux/uinput.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/utsname.h>
#include <unistd.h>

static void result(const char *key,int ok){
    dprintf(2,"IronA17: %s=%s\n",key,ok?"PASS":"FAIL");
}
static int dmabuf(void){
    int heap=open("/dev/dma_heap/system",O_RDWR|O_CLOEXEC);
    if(heap<0)return 0;
    struct dma_heap_allocation_data a={.len=4096,.fd_flags=O_RDWR|O_CLOEXEC};
    if(ioctl(heap,DMA_HEAP_IOCTL_ALLOC,&a)<0){close(heap);return 0;}
    close(heap);
    int fd=(int)a.fd,ok=0;
    unsigned char *p=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    if(p==MAP_FAILED){close(fd);return 0;}
    struct dma_buf_sync s={.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_RW};
    if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)==0){
        memset(p,0x5a,4096);
        s.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_RW;
        if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)==0){
            s.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ;
            if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)==0){
                ok=1;for(size_t i=0;i<4096;i++)if(p[i]!=0x5a){ok=0;break;}
                s.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ;
                if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)<0)ok=0;
            }
        }
    }
    munmap(p,4096);close(fd);return ok;
}
static int axis(int fd,unsigned short code,int max){
    struct uinput_abs_setup a={.code=code,.absinfo={.minimum=0,.maximum=max}};
    return ioctl(fd,UI_SET_ABSBIT,code)==0 && ioctl(fd,UI_ABS_SETUP,&a)==0;
}
static int emit(int fd,unsigned short type,unsigned short code,int value){
    struct input_event e={.type=type,.code=code,.value=value};
    return write(fd,&e,sizeof(e))==(ssize_t)sizeof(e);
}
static int find_event(const char *name){
    for(int j=0;j<30;j++){
        for(int i=0;i<32;i++){
            char path[64],n[128]={0};snprintf(path,sizeof(path),"/dev/input/event%d",i);
            int fd=open(path,O_RDONLY|O_NONBLOCK|O_CLOEXEC);
            if(fd<0)continue;
            if(ioctl(fd,EVIOCGNAME(sizeof(n)),n)>=0 && !strcmp(name,n))return fd;
            close(fd);
        }
        usleep(100000);
    }
    return -1;
}
static int input_probe(int pen){
    int fd=open("/dev/uinput",O_WRONLY|O_NONBLOCK|O_CLOEXEC),ev=-1,ok=0,created=0;
    const char *name=pen?"IronA17-VirtualPen":"IronA17-VirtualTouch";
    if(fd<0)return 0;
    if(ioctl(fd,UI_SET_EVBIT,EV_KEY)<0||ioctl(fd,UI_SET_EVBIT,EV_ABS)<0||ioctl(fd,UI_SET_KEYBIT,BTN_TOUCH)<0)goto done;
    if(pen){
        if(ioctl(fd,UI_SET_KEYBIT,BTN_TOOL_PEN)<0||!axis(fd,ABS_X,2560)||!axis(fd,ABS_Y,1600)||!axis(fd,ABS_PRESSURE,4095))goto done;
    }else{
        if(!axis(fd,ABS_MT_SLOT,9)||!axis(fd,ABS_MT_TRACKING_ID,65535)||!axis(fd,ABS_MT_POSITION_X,2560)||!axis(fd,ABS_MT_POSITION_Y,1600))goto done;
    }
    struct uinput_setup u={.id={.bustype=BUS_VIRTUAL,.vendor=1,.product=1,.version=1}};
    snprintf(u.name,sizeof(u.name),"%s",name);
    if(ioctl(fd,UI_DEV_SETUP,&u)<0||ioctl(fd,UI_DEV_CREATE)<0)goto done;
    created=1;
    ev=find_event(name);if(ev<0)goto done;
    if(pen){
        if(!emit(fd,EV_KEY,BTN_TOOL_PEN,1)||!emit(fd,EV_KEY,BTN_TOUCH,1)||!emit(fd,EV_ABS,ABS_X,100)||!emit(fd,EV_ABS,ABS_Y,200)||!emit(fd,EV_ABS,ABS_PRESSURE,777))goto done;
    }else{
        if(!emit(fd,EV_ABS,ABS_MT_SLOT,0)||!emit(fd,EV_ABS,ABS_MT_TRACKING_ID,42)||!emit(fd,EV_ABS,ABS_MT_POSITION_X,100)||!emit(fd,EV_ABS,ABS_MT_POSITION_Y,200)||!emit(fd,EV_KEY,BTN_TOUCH,1))goto done;
    }
    if(!emit(fd,EV_SYN,SYN_REPORT,0))goto done;
    int x=0,y=0,pressure=0,tool=0,touch=0,sync=0;
    for(int j=0;j<10&&!sync;j++){
        struct pollfd pfd={.fd=ev,.events=POLLIN};if(poll(&pfd,1,500)<=0)continue;
        struct input_event e[32];ssize_t n=read(ev,e,sizeof(e));if(n<0)continue;
        for(size_t i=0;i<(size_t)n/sizeof(e[0]);i++){
            if(e[i].type==EV_ABS&&e[i].code==(pen?ABS_X:ABS_MT_POSITION_X)&&e[i].value==100)x=1;
            if(e[i].type==EV_ABS&&e[i].code==(pen?ABS_Y:ABS_MT_POSITION_Y)&&e[i].value==200)y=1;
            if(e[i].type==EV_ABS&&e[i].code==(pen?ABS_PRESSURE:ABS_MT_TRACKING_ID)&&e[i].value==(pen?777:42))pressure=1;
            if(e[i].type==EV_KEY&&e[i].code==BTN_TOOL_PEN&&e[i].value==1)tool=1;
            if(e[i].type==EV_KEY&&e[i].code==BTN_TOUCH&&e[i].value==1)touch=1;
            if(e[i].type==EV_SYN&&e[i].code==SYN_REPORT)sync=1;
        }
    }
    ok=x&&y&&pressure&&touch&&sync&&(!pen||tool);
done:
    if(ev>=0)close(ev);
    if(created)ioctl(fd,UI_DEV_DESTROY);
    close(fd);return ok;
}
int main(void){
    if(getpid()!=1)return 2;
    if(mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL)||
       mount("sysfs","/sys","sysfs",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL)||
       mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755")){result("RESULT",0);goto idle;}
    struct utsname u;if(uname(&u)==0)dprintf(2,"IronA17: kernelrelease=%s\n",u.release);
    int d=dmabuf();result("dmabuf_heap",d);
    int t=input_probe(0);result("virtual_multitouch",t);
    int p=input_probe(1);result("virtual_pen_pressure",p);
    result("RESULT",d&&t&&p);
idle:
    for(;;)pause();
}
