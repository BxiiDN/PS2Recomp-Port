/*
 * PS2X freestanding fixture: a tiny, original, open-source PS2 EE program
 * (MIT) used to validate the PS2Recomp pipeline without any game data.
 * Built for the R5900 with a stock MIPS GCC; no PS2 SDK needed.
 *
 * printf() below is a placeholder: the TOML lists it as a stub, so the
 * recompiled call goes to the PS2Recomp runtime's own printf handler.
 */
typedef unsigned int u32;

int printf(const char *fmt, ...) __attribute__((noipa, used));
int printf(const char *fmt, ...)
{
    (void)fmt;
    return 0;
}

static u32 table[64];

static u32 __attribute__((noipa)) fib(u32 n)
{
    u32 a = 0, b = 1;
    while (n--) {
        u32 t = a + b;
        a = b;
        b = t;
    }
    return a;
}

static u32 __attribute__((noipa)) checksum(const u32 *p, u32 n)
{
    u32 h = 0x811C9DC5u;
    for (u32 i = 0; i < n; i++) {
        h ^= p[i];
        h *= 0x01000193u;
    }
    return h;
}

static int __attribute__((noipa)) sort_check(void)
{
    /* insertion sort on a pseudo-random table, then verify order */
    u32 x = 12345u;
    for (u32 i = 0; i < 64; i++) {
        x = x * 1103515245u + 12345u;
        table[i] = (x >> 8) & 0xFFFF;
    }
    for (u32 i = 1; i < 64; i++) {
        u32 v = table[i];
        int j = (int)i - 1;
        while (j >= 0 && table[j] > v) {
            table[j + 1] = table[j];
            j--;
        }
        table[j + 1] = v;
    }
    for (u32 i = 1; i < 64; i++)
        if (table[i - 1] > table[i])
            return 0;
    return 1;
}

int __attribute__((noipa)) main(void)
{
    u32 f = fib(20);
    int sorted = sort_check();
    u32 sum = checksum(table, 64);
    printf("PS2X_FIXTURE_BEGIN\n");
    printf("fib20=%u sorted=%d checksum=0x%08x\n", f, sorted, sum);
    if (f == 6765u && sorted)
        printf("PS2X_FIXTURE_OK\n");
    else
        printf("PS2X_FIXTURE_FAIL\n");
    return 0;
}

/* Entry point. After the self-test the program idles like a game would
 * (SleepThread, kernel syscall 0x32) so the window stays open. */
void _start(void)
{
    main();
    printf("PS2X_FIXTURE_IDLE (SleepThread)\n");
    for (;;)
        __asm__ volatile("li $v1, 0x32\n\tsyscall" ::: "v1", "memory");
}
