/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Isolated VM-only init. No external storage, network, firmware or shell. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/android/binder.h>
#include <linux/android/binderfs.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <unistd.h>

static void report(const char *key, const char *value) {
    dprintf(2, "IronA15: %s=%s\n", key, value);
}
static int binder_probe(void) {
    if (mkdir("/dev/binderfs", 0755) && errno != EEXIST) return -1;
    if (mount("binder", "/dev/binderfs", "binder", MS_NOSUID|MS_NOEXEC, NULL)) return -1;
    int ctl=open("/dev/binderfs/binder-control", O_RDWR|O_CLOEXEC);
    if(ctl<0) return -1;
    struct binderfs_device dev={0};
    strcpy(dev.name,"iron-a15");
    int ret=ioctl(ctl,BINDER_CTL_ADD,&dev);
    close(ctl);
    if(ret<0) return -1;
    int fd=open("/dev/binderfs/iron-a15",O_RDWR|O_CLOEXEC);
    if(fd<0) return -1;
    struct binder_version ver={0};
    ret=ioctl(fd,BINDER_VERSION,&ver);
    close(fd);
    if(ret<0) return -1;
    dprintf(2,"IronA15: binder_protocol=%d\n",ver.protocol_version);
    return ver.protocol_version==BINDER_CURRENT_PROTOCOL_VERSION ? 0 : -1;
}
static int signature_enforced(void) {
    char v=0;
    int fd=open("/sys/module/module/parameters/sig_enforce", O_RDONLY|O_CLOEXEC);
    if(fd<0) return -1;
    ssize_t n=read(fd,&v,1);
    close(fd);
    return n==1 && v=='Y' ? 0 : -1;
}
int main(void) {
    if(getpid()!=1) return 2;
    if(mount("proc","/proc","proc",MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL) ||
       mount("sysfs","/sys","sysfs",MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC,NULL) ||
       mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755")) {
        report("mounts","FAIL"); goto idle;
    }
    struct utsname u;
    if(uname(&u)==0) report("kernelrelease",u.release);
    if(signature_enforced()!=0) { report("signature_enforcement","FAIL"); goto idle; }
    report("signature_enforcement","PASS");
    int fd=memfd_create("iron-a15",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    int memfd_ok=(fd>=0 && ftruncate(fd,4096)==0 && fcntl(fd,F_ADD_SEALS,F_SEAL_SHRINK|F_SEAL_GROW)==0);
    if(fd>=0)close(fd);
    report("memfd",memfd_ok?"PASS":"FAIL");
    int binder_ok=binder_probe()==0;
    report("binderfs",binder_ok?"PASS":"FAIL");
    FILE *list=fopen("/module-order","r");
    if(!list) {report("module_order","FAIL"); goto idle;}
    char path[512]; unsigned count=0,failures=0;
    while(fgets(path,sizeof(path),list)){
        path[strcspn(path,"\r\n")]=0;
        if(strncmp(path,"/mods/",6)||strstr(path,"..")) {failures++;break;}
        fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
        int err=0;
        if(fd<0)err=errno;
        else {if(syscall(SYS_finit_module,fd,"",0)<0)err=errno;close(fd);}
        count++;
        if(err){failures++;dprintf(2,"IronA15: MODULE FAIL %s errno=%d (%s)\n",path,err,strerror(err));}
        else dprintf(2,"IronA15: MODULE PASS %s\n",path);
    }
    fclose(list);
    dprintf(2,"IronA15: MODULE_SUMMARY count=%u failures=%u\n",count,failures);
    report("RESULT",count&&failures==0&&memfd_ok&&binder_ok?"PASS":"FAIL");
idle:
    for(;;)pause();
}
