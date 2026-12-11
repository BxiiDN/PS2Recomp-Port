/*
 * PS2X ps2sdk fixture: an original open-source homebrew program (MIT) built
 * with the official ps2dev toolchain. Exercises the real SDK startup code
 * (crt0, kernel init, newlib printf) through PS2Recomp, unlike the
 * freestanding fixture.
 */
#include <stdio.h>
#include <string.h>
#include <kernel.h>

static unsigned fib(unsigned n)
{
    unsigned a = 0, b = 1;
    while (n--) {
        unsigned t = a + b;
        a = b;
        b = t;
    }
    return a;
}

int main(int argc, char *argv[])
{
    char buf[64];
    (void)argc;
    (void)argv;
    printf("PS2X_SDK_FIXTURE_BEGIN\n");
    snprintf(buf, sizeof(buf), "fib(24)=%u", fib(24));
    printf("%s thread=%d\n", buf, GetThreadId());
    if (fib(24) == 46368u && strcmp(buf, "fib(24)=46368") == 0)
        printf("PS2X_SDK_FIXTURE_OK\n");
    else
        printf("PS2X_SDK_FIXTURE_FAIL\n");
    SleepThread(); /* idle like a game so the window stays open */
    return 0;
}
