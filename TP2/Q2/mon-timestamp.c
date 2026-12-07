#include "sys/alt_timestamp.h"
#include "alt_types.h"

static inline __attribute__((always_inline)) alt_u32 mon_timestamp(void)
{
    alt_u32 l, h;
    IOWR(TIMER_TS_BASE, REG_SNAPL, 0);
    l = IORD(TIMER_TS_BASE, REG_SNAPL) & 0xFFFFu;
    h = IORD(TIMER_TS_BASE, REG_SNAPH);
    return ~((h << 16) | l);
}