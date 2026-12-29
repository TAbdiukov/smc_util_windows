#ifndef TEST_SYS_IO_H
#define TEST_SYS_IO_H

#include <errno.h>
#include "mock_smc.h"

static inline int ioperm(unsigned long base, unsigned long count, int enable)
{
    if (base == 0x300 && count == 0x20 && enable == 1)
        return 0;
    errno = EINVAL;
    return -1;
}

#define inb(port) mock_inb(port)
#define outb(value, port) mock_outb(value, port)

#endif
