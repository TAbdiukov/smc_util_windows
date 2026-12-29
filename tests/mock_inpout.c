#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdlib.h>
#include "mock_smc.h"

#ifdef _WIN64
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#pragma comment(linker, "/export:Inp32=_Inp32@4")
#pragma comment(linker, "/export:Out32=_Out32@8")
#pragma comment(linker, "/export:IsInpOutDriverOpen=_IsInpOutDriverOpen@0")
#endif

EXPORT SHORT WINAPI Inp32(SHORT port)
{
    return mock_inb((uint16_t)port);
}

EXPORT void WINAPI Out32(SHORT port, SHORT value)
{
    mock_outb((uint8_t)value, (uint16_t)port);
}

EXPORT BOOL WINAPI IsInpOutDriverOpen(void)
{
    return getenv("SMC_MOCK_DRIVER_CLOSED") == NULL;
}
