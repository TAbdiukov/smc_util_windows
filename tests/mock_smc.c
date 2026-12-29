#include "mock_smc.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { DATA_PORT = 0x300, STATUS_PORT = 0x304, ERROR_PORT = 0x31e };
enum { READ_KEY = 0x10, WRITE_KEY, KEY_BY_INDEX, KEY_INFO };
enum { DATA_READY = 0x01, INPUT_CLOSED = 0x02, BUSY = 0x04 };

static const struct {
    char name[5];
    char type[5];
    uint8_t size;
} keys[] = {
    { "#KEY", "ui32", 4 }, { "FNum", "ui8 ", 1 }, { "MVHR", "flag", 1 },
    { "MVMR", "ui8 ", 1 }, { "TST2", "ui16", 2 }
};
enum { KEY_COUNT = sizeof(keys) / sizeof(keys[0]) };

static uint8_t values[KEY_COUNT][4] = { { 0, 0, 0, KEY_COUNT }, { 1 } };
static const char *state_path;
static const char *log_path;
static uint8_t command, error_code, argument[4], buffer[6];
static unsigned int position, length, offset;
static int key, acknowledge_write;

static void initialize(void)
{
    FILE *file;

    if (state_path)
        return;
    state_path = getenv("SMC_MOCK_STATE");
    log_path = getenv("SMC_MOCK_LOG");
    if (!state_path || !log_path)
        abort();

    file = fopen(state_path, "rb");
    if (file) {
        if (fread(values, sizeof(values), 1, file) != 1 || fclose(file))
            abort();
    }
}

static void finish_write(void)
{
    FILE *file = fopen(log_path, "a");
    const char *fail_key = getenv("SMC_MOCK_FAIL_WRITE");
    int fail = fail_key && strcmp(fail_key, keys[key].name) == 0;
    unsigned int i;

    if (!file)
        abort();
    fprintf(file, "%s %s ", fail ? "fail" : "write", keys[key].name);
    for (i = 0; i < length; ++i)
        fprintf(file, "%02x", buffer[i]);
    if (fputc('\n', file) == EOF || fclose(file))
        abort();

    if (fail) {
        error_code = 0x84;
        return;
    }
    memcpy(values[key], buffer, length);
    file = fopen(state_path, "wb");
    if (!file || fwrite(values, sizeof(values), 1, file) != 1 || fclose(file))
        abort();
    command = 0;
    /* Linux checks the last byte's acknowledgment. Windows then waits for idle. */
    acknowledge_write = 1;
}

static void prepare_transfer(uint8_t size)
{
    uint32_t index;

    offset = 0;
    length = size;
    if (command == KEY_BY_INDEX) {
        index = ((uint32_t)argument[0] << 24) | ((uint32_t)argument[1] << 16) |
                ((uint32_t)argument[2] << 8) | argument[3];
        if (index >= KEY_COUNT || size != 4) {
            error_code = 0x84;
            return;
        }
        memcpy(buffer, keys[index].name, 4);
        return;
    }

    for (key = 0; key < KEY_COUNT; ++key) {
        if (memcmp(argument, keys[key].name, 4) == 0)
            break;
    }
    if (key == KEY_COUNT || size != (command == KEY_INFO ? 6 : keys[key].size)) {
        error_code = 0x84;
        return;
    }
    if (command == KEY_INFO) {
        buffer[0] = keys[key].size;
        memcpy(buffer + 1, keys[key].type, 4);
        buffer[5] = 0xc0;
    } else if (command == READ_KEY) {
        memcpy(buffer, values[key], length);
    }
}

uint8_t mock_inb(uint16_t port)
{
    uint8_t value;

    if (port == ERROR_PORT)
        return error_code;
    if (port == STATUS_PORT) {
        if (error_code)
            return BUSY | INPUT_CLOSED;
        if (acknowledge_write) {
            acknowledge_write = 0;
            return BUSY;
        }
        if (!command)
            return 0;
        if (command != WRITE_KEY && position == 5 && offset < length)
            return BUSY | DATA_READY;
        return BUSY;
    }
    if (port != DATA_PORT || !command || command == WRITE_KEY || offset >= length)
        abort();
    value = buffer[offset++];
    if (offset == length)
        command = 0;
    return value;
}

void mock_outb(uint8_t value, uint16_t port)
{
    initialize();
    if (port == STATUS_PORT) {
        if (value < READ_KEY || value > KEY_INFO)
            abort();
        command = value;
        position = 0;
        error_code = 0;
        return;
    }
    if (port != DATA_PORT || !command || error_code)
        abort();
    if (position < 4) {
        argument[position++] = value;
    } else if (position == 4) {
        ++position;
        prepare_transfer(value);
    } else {
        if (command != WRITE_KEY || offset >= length)
            abort();
        buffer[offset++] = value;
        if (offset == length)
            finish_write();
    }
}
