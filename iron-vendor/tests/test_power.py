#!/usr/bin/env python3
"""Host regression tests for the exact patched function bodies; not Android HAL builds."""
import pathlib
import subprocess
import sys
import tempfile

def extract(path, signature):
    text = path.read_text()
    start = text.index(signature)
    opening = text.index("{", start)
    depth = 0
    for pos in range(opening, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return text[start:pos+1]
    raise RuntimeError("unbalanced function: " + signature)

source = pathlib.Path(sys.argv[1])
mode = extract(source / "power/Power.cpp", "ndk::ScopedAStatus Power::setMode(")
display = extract(source / "power/power-msmnile.c", "int set_interactive_override(")
support = extract(source / "power/Power.cpp", "ndk::ScopedAStatus Power::isModeSupported(")
header = (source / "power/Power.h").read_text()
fields = header.split("    private:", 1)[1].split("};", 1)[0]

shim = r"""
#include <cassert>
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <mutex>
#include <sstream>
#include <string>
#include <unistd.h>
#include <cstddef>
#include <cstdint>
#define LOG(x) std::ostringstream()
#define ALOGE(...) do {} while (0)
#define EX_ILLEGAL_STATE 5
#define HINT_HANDLED 0
#define SYS_DISPLAY_PWR "/sys/kernel/hbtp/display_pwr"
enum class Mode {
 DOUBLE_TAP_TO_WAKE, LOW_POWER, LAUNCH, EXPENSIVE_RENDERING, DEVICE_IDLE,
 DISPLAY_INACTIVE, AUDIO_STREAMING_LOW_LATENCY, CAMERA_STREAMING_SECURE,
 CAMERA_STREAMING_LOW, CAMERA_STREAMING_MID, CAMERA_STREAMING_HIGH, VR,
 INTERACTIVE, SUSTAINED_PERFORMANCE, FIXED_PERFORMANCE
};
namespace ndk {
struct ScopedAStatus {
 int status;
 static ScopedAStatus ok() {return {0};}
 static ScopedAStatus fromExceptionCode(int e) {return {e};}
};
}
using ndk::ScopedAStatus;
struct Result {
 bool transport, accepted;
 bool isOk() const {return transport;}
 explicit operator bool() const {return accepted;}
};
struct ITouchFeature {
 static ITouchFeature *available;
 static int lookups;
 static ITouchFeature *tryGetService() { ++lookups; return available; }
 Result result {true,true};
 int last = -1;
 Result setTouchMode(int mode,int enabled) {
   assert(mode == 14); last = enabled; return result;
 }
};
ITouchFeature *ITouchFeature::available = nullptr;
int ITouchFeature::lookups=0;
struct TouchRef {
 ITouchFeature *p=nullptr;
 explicit operator bool() const { return p != nullptr; }
 ITouchFeature *operator->() const {return p;}
 TouchRef& operator=(ITouchFeature *next){p=next;return *this;}
 void clear(){p=nullptr;}
} gTouchFeatureService;
struct Power { ScopedAStatus setMode(Mode,bool); ScopedAStatus isModeSupported(Mode,bool*); private:
""" + fields + r"""
};
enum { POWER_HINT_INTERACTION, POWER_HINT_SUSTAINED_PERFORMANCE };
int boosts=0, changes=0;
bool interactive=false;
void setInteractive(bool value) {++changes; interactive=value;}
void power_hint(int hint, void*) {if(hint==POWER_HINT_INTERACTION)++boosts;}
int opens=0,writes=0,closes=0;
bool openFails=false,writeFails=false,shortWrite=false;
char written='?';
int fake_open(const char *path,int flags) {
 assert(std::string(path)==SYS_DISPLAY_PWR);
 assert((flags & O_ACCMODE)==O_WRONLY);
 assert(flags & O_CLOEXEC);
 ++opens;
 if(openFails) {errno=ENOENT;return -1;}
 return 9;
}
ssize_t fake_write(int fd,const void *buf,size_t len) {
 assert(fd==9 && len==1); ++writes;
 if(writeFails){errno=EIO;return -1;}
 if(shortWrite)return 0;
 written=*static_cast<const char*>(buf);
 return 1;
}
int fake_close(int fd) {assert(fd==9);++closes;return 0;}
#define open fake_open
#define write fake_write
#define close fake_close
"""
tests = r"""
int main() {
 Power p;
 assert(p.setMode(Mode::INTERACTIVE,false).status==0);
 assert(changes==1 && !interactive && boosts==0);
 assert(p.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==2 && interactive && boosts==1);
 assert(p.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==3 && interactive && boosts==1);
 bool supported=false;
 assert(p.isModeSupported(Mode::LOW_POWER,&supported).status==0 && supported);
 assert(p.isModeSupported(Mode::CAMERA_STREAMING_SECURE,&supported).status==0 && !supported);
 assert(p.setMode(Mode::LOW_POWER,true).status==0);
 assert(p.setMode(Mode::INTERACTIVE,false).status==0);
 assert(p.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==5 && interactive && boosts==1);
 assert(p.setMode(Mode::LOW_POWER,false).status==0);
 assert(p.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==6 && interactive && boosts==1);
 assert(p.setMode(Mode::INTERACTIVE,false).status==0);
 assert(p.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==8 && interactive && boosts==2);
 Power restarted;
 assert(restarted.setMode(Mode::INTERACTIVE,true).status==0);
 assert(changes==9 && interactive && boosts==3);
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,true).status==EX_ILLEGAL_STATE);
 ITouchFeature service;
 ITouchFeature::available=&service;
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,true).status==0 && service.last==1);
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,false).status==0 && service.last==0);
 service.result={true,false};
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,true).status==EX_ILLEGAL_STATE);
 service.result={false,false};
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,true).status==EX_ILLEGAL_STATE);
 assert(!gTouchFeatureService);
 service.result={true,true};
 assert(p.setMode(Mode::DOUBLE_TAP_TO_WAKE,true).status==0);
 assert(ITouchFeature::lookups==3);
 assert(set_interactive_override(0)==0 && opens==1 && closes==1 && written=='0');
 assert(set_interactive_override(1)==0 && opens==2 && closes==2 && written=='1');
 openFails=true;
 assert(set_interactive_override(0)==0 && opens==3 && writes==2 && closes==2);
 openFails=false; writeFails=true;
 assert(set_interactive_override(0)==0 && opens==4 && writes==3 && closes==3);
 writeFails=false;shortWrite=true;
 assert(set_interactive_override(0)==0 && opens==5 && writes==4 && closes==4);
 shortWrite=false;
 assert(set_interactive_override(0)==0 && opens==6 && writes==5 && closes==5 && written=='0');
}
"""
with tempfile.TemporaryDirectory() as directory:
    path = pathlib.Path(directory)
    (path / "test.cpp").write_text(shim + mode + "\n" + support + "\n" + display + "\n" + tests)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",
                    str(path/"test.cpp"),"-o",str(path/"test")],check=True)
    subprocess.run([str(path/"test")],check=True)
print("PASS: Alpha 1 regressions; Alpha 2 Battery Saver gating, duplicate wake suppression, resumed normal boost and mode advertisement")
