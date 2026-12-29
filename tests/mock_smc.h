#ifndef MOCK_SMC_H
#define MOCK_SMC_H

#include <stdint.h>

uint8_t mock_inb(uint16_t port);
void mock_outb(uint8_t value, uint16_t port);

#endif
