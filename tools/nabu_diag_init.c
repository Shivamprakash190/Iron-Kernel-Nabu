/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Standalone diagnostic PID1, no storage mounts, modules, shell or networking. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <drm.h>
#include <drm_mode.h>

static const uint32_t colors[] = {0xff143e64,0xff14865c,0xffe5aa41,0xffeeeeee};
static void fill(uint8_t *mem,uint32_t w,uint32_t h,uint32_t pitch) {
    for (uint32_t y=0;y<h;y++) {
        uint32_t *row=(uint32_t *)(mem+(size_t)y*pitch);
        for(uint32_t x=0;x<w;x++) row[x]=colors[(uint64_t)x*4/w];
    }
}
static void note(const char *s) {
    dprintf(STDERR_FILENO,"IronA11: %s\n",s);
    int fd=open("/dev/kmsg",O_WRONLY|O_CLOEXEC|O_NOCTTY);
    if(fd>=0){dprintf(fd,"<6>IronA11: %s\n",s);close(fd);}
}
static int draw(int fd){
    struct drm_mode_card_res res={0}; uint32_t conn_ids[64]={0},crtc_ids[32]={0};
    if(ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&res)<0||!res.count_connectors||!res.count_crtcs||res.count_connectors>64||res.count_crtcs>32)return -1;
    uint32_t nc=res.count_connectors,nr=res.count_crtcs;
    res.connector_id_ptr=(uintptr_t)conn_ids;res.crtc_id_ptr=(uintptr_t)crtc_ids;
    res.count_fbs=0;res.count_encoders=0;
    if(ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&res)<0||res.count_connectors>nc||res.count_crtcs>nr)return -1;
    for(uint32_t i=0;i<res.count_connectors;i++){
        struct drm_mode_get_connector conn={.connector_id=conn_ids[i]};
        struct drm_mode_modeinfo modes[64]={0};uint32_t encoders[32]={0};
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&conn)<0||conn.connection!=1||!conn.count_modes||conn.count_modes>64||!conn.count_encoders||conn.count_encoders>32)continue;
        uint32_t nm=conn.count_modes,ne=conn.count_encoders;
        conn.modes_ptr=(uintptr_t)modes;conn.encoders_ptr=(uintptr_t)encoders;conn.count_props=0;
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&conn)<0||conn.count_modes>nm||conn.count_encoders>ne||conn.connection!=1)continue;
        uint32_t crtc=0;
        for(uint32_t j=0;j<conn.count_encoders&&!crtc;j++){
            struct drm_mode_get_encoder enc={.encoder_id=encoders[j]};
            if(ioctl(fd,DRM_IOCTL_MODE_GETENCODER,&enc)<0)continue;
            if(enc.crtc_id)crtc=enc.crtc_id;
            else for(uint32_t k=0;k<res.count_crtcs;k++)if(enc.possible_crtcs&(1u<<k)){crtc=crtc_ids[k];break;}
        }
        if(!crtc)continue;
        uint32_t m=0;for(uint32_t j=0;j<conn.count_modes;j++)if(modes[j].type&DRM_MODE_TYPE_PREFERRED){m=j;break;}
        struct drm_mode_modeinfo mode=modes[m];
        if(!mode.hdisplay||!mode.vdisplay||mode.hdisplay>4096||mode.vdisplay>4096)continue;
        struct drm_mode_create_dumb dumb={.width=mode.hdisplay,.height=mode.vdisplay,.bpp=32};
        if(ioctl(fd,DRM_IOCTL_MODE_CREATE_DUMB,&dumb)<0)continue;
        struct drm_mode_destroy_dumb destroy={.handle=dumb.handle};
        if(dumb.pitch < dumb.width*4 || dumb.size < (uint64_t)dumb.pitch*dumb.height || dumb.size>128*1024*1024ULL){ioctl(fd,DRM_IOCTL_MODE_DESTROY_DUMB,&destroy);continue;}
        struct drm_mode_fb_cmd fb={.width=dumb.width,.height=dumb.height,.pitch=dumb.pitch,.bpp=32,.depth=24,.handle=dumb.handle};
        if(ioctl(fd,DRM_IOCTL_MODE_ADDFB,&fb)<0){ioctl(fd,DRM_IOCTL_MODE_DESTROY_DUMB,&destroy);continue;}
        struct drm_mode_map_dumb map={.handle=dumb.handle};
        if(ioctl(fd,DRM_IOCTL_MODE_MAP_DUMB,&map)==0){
            void *p=mmap(NULL,dumb.size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,map.offset);
            if(p!=MAP_FAILED){
                fill(p,dumb.width,dumb.height,dumb.pitch);
                struct drm_mode_crtc set={.set_connectors_ptr=(uintptr_t)&conn.connector_id,.count_connectors=1,.crtc_id=crtc,.fb_id=fb.fb_id,.mode_valid=1,.mode=mode};
                if(ioctl(fd,DRM_IOCTL_MODE_SETCRTC,&set)==0){note("DRM test pattern requested; hardware display still needs visual confirmation");return 0;}
                munmap(p,dumb.size);
            }
        }
        ioctl(fd,DRM_IOCTL_MODE_RMFB,&fb.fb_id);ioctl(fd,DRM_IOCTL_MODE_DESTROY_DUMB,&destroy);
    }
    return -1;
}
int main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"--selftest")){
        uint32_t p[16]={0};fill((uint8_t*)p,8,2,32);for(unsigned i=0;i<16;i++)if(p[i]!=colors[(i%8)/2])return 1;
        puts("PASS: ARM64 diagnostic pattern self-test (no device I/O)");return 0;
    }
    if(getpid()!=1){fputs("Refusing: intended only as isolated diagnostic PID1\n",stderr);return 2;}
    mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL);
    mount("sysfs","/sys","sysfs",MS_NOSUID|MS_NODEV|MS_NOEXEC|MS_RDONLY,NULL);
    mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755");
    note("Standalone diagnostic init started; no Android, storage, firmware, modules or installer");
    for(unsigned attempt=0;attempt<20;attempt++){
        for(unsigned i=0;i<8;i++){
            char path[64];struct stat st;snprintf(path,sizeof(path),"/dev/dri/card%u",i);
            if(lstat(path,&st)<0||!S_ISCHR(st.st_mode))continue;
            int fd=open(path,O_RDWR|O_CLOEXEC|O_NOFOLLOW);
            if(fd>=0){if(draw(fd)==0)goto idle;close(fd);}
        }
        sleep(1);
    }
    note("No working DRM test pattern found; no persistent state changed");
idle:
    for(;;)pause();
}
